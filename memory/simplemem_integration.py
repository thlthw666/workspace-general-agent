#!/usr/bin/env python3
"""
SimplerMem Integration（workspace-general-agent 本地覆盖版）

修复点：
- 不再把绝对时间替换成 [DATE]/[TIME] 占位符
- 仅做“格式归一化”，保留真实时间信息
"""

import re
from typing import Dict, List, Tuple


class SimpleMemPreprocessor:
    """SimplerMem预处理器（保留真实时间）"""

    def __init__(self,
                 enabled: bool = True,
                 time_normalization: bool = True,
                 density_filtering: bool = True,
                 density_threshold: float = 0.35):
        self.enabled = enabled
        self.time_normalization = time_normalization
        self.density_filtering = density_filtering
        self.density_threshold = density_threshold

        # 仅做格式标准化，不注入占位符
        self.time_patterns = [
            # 2026-03-01T08:30:00 -> 2026-03-01 08:30:00
            (re.compile(r'(\d{4}-\d{2}-\d{2})T(\d{2}:\d{2}:\d{2})'), lambda m: f"{m.group(1)} {m.group(2)}"),
            # 2026/03/01 -> 2026-03-01
            (re.compile(r'(\d{4})/(\d{2})/(\d{2})'), lambda m: f"{m.group(1)}-{m.group(2)}-{m.group(3)}"),
            # 08：30 -> 08:30（中文冒号）
            (re.compile(r'(\d{2})：(\d{2})(?::(\d{2}))?'), self._normalize_cn_colon_time),
        ]

        self.low_density_patterns = [
            r'^\s*$',
            r'^\s*[-=]+\s*$',
            r'^\s*\*+\s*$',
            r'^\s*#+\s*$',
        ]

    @staticmethod
    def _normalize_cn_colon_time(match: re.Match) -> str:
        hh = match.group(1)
        mm = match.group(2)
        ss = match.group(3)
        return f"{hh}:{mm}:{ss}" if ss else f"{hh}:{mm}"

    def process_memory_text(self, text: str) -> Dict:
        if not self.enabled:
            return {'content': text, 'should_store': True, 'metadata': {}}

        original_length = len(text)
        processed_text = text
        time_replacements = 0

        if self.time_normalization:
            processed_text, time_replacements = self._normalize_time(processed_text)

        density_score = self._calculate_density(processed_text)
        should_store = True
        if self.density_filtering and density_score < self.density_threshold:
            should_store = False

        processed_length = len(processed_text)
        compression_ratio = (1 - processed_length / original_length) * 100 if original_length > 0 else 0

        return {
            'content': processed_text,
            'should_store': should_store,
            'metadata': {
                'original_length': original_length,
                'processed_length': processed_length,
                'compression_ratio': compression_ratio,
                'density_score': density_score,
                'time_replacements': time_replacements,
            }
        }

    def _normalize_time(self, text: str) -> Tuple[str, int]:
        normalized = text
        replacements = 0

        for pattern, repl in self.time_patterns:
            def _wrapped(m):
                nonlocal replacements
                old = m.group(0)
                new = repl(m)
                if new != old:
                    replacements += 1
                return new

            normalized = pattern.sub(_wrapped, normalized)

        return normalized, replacements

    def _calculate_density(self, text: str) -> float:
        lines = text.split('\n')
        total_lines = len(lines)
        if total_lines == 0:
            return 0.0

        valid_lines = 0
        meaningful_words = 0

        for line in lines:
            is_low_density = any(re.match(pattern, line) for pattern in self.low_density_patterns)
            if not is_low_density and line.strip():
                valid_lines += 1
                for word in line.split():
                    clean_word = re.sub(r'[^\w\u4e00-\u9fff]', '', word)
                    if len(clean_word) > 2:
                        meaningful_words += 1

        line_density = valid_lines / total_lines if total_lines > 0 else 0
        word_density = meaningful_words / (total_lines * 5) if total_lines > 0 else 0
        density_score = (line_density * 0.4 + word_density * 0.6)
        return min(1.0, density_score)

    def batch_process(self, texts: List[str]) -> List[Dict]:
        return [self.process_memory_text(text) for text in texts]
