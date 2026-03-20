# 文风克隆系统 (Style Cloner) 实施方案

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** 构建一个能够分析专业作者文章风格、提取语言特征、并生成高度相似甚至超越原文风格的文章克隆系统

**Architecture:** 采用分层架构：1) 语料采集与预处理层 2) 风格特征提取与分析层 3) 风格向量化表示层 4) 生成引擎层 5) 质量评估与反馈层。使用 RAG + 微调大模型结合的方式实现风格迁移。

**Tech Stack:** Python, LangChain/LlamaIndex, OpenAI/Claude API, ChromaDB/Pinecone, sentence-transformers, spaCy, scikit-learn

---

## 📚 Phase 1: 基础架构搭建

### Task 1: 项目初始化

**Files:**
- Create: `pyproject.toml`
- Create: `README.md`
- Create: `.env.example`

**Step 1: 初始化项目配置**

```toml
# pyproject.toml
[project]
name = "style-cloner"
version = "0.1.0"
description = "Author style cloning and article generation system"
dependencies = [
    "openai>=1.0.0",
    "langchain>=0.1.0",
    "chromadb>=0.4.0",
    "sentence-transformers>=2.2.0",
    "spacy>=3.7.0",
    "scikit-learn>=1.3.0",
    "pandas>=2.0.0",
    "numpy>=1.24.0",
    "tiktoken>=0.5.0",
    "python-dotenv>=1.0.0",
    "typer>=0.9.0",
    "rich>=13.0.0",
]

[project.optional-dependencies]
dev = ["pytest>=7.0", "black", "ruff", "mypy"]
```

**Step 2: 创建环境变量模板**

```bash
# .env.example
OPENAI_API_KEY=your_openai_key_here
ANTHROPIC_API_KEY=your_claude_key_here
CHROMA_DB_PATH=./data/chroma_db
DEFAULT_MODEL=gpt-4-turbo-preview
EMBEDDING_MODEL=text-embedding-3-small
```

**Step 3: Commit**

```bash
git init
git add .
git commit -m "feat: initialize style-cloner project"
```

---

### Task 2: 核心目录结构

**Files:**
- Create: `src/style_cloner/__init__.py`
- Create: `src/style_cloner/config.py`
- Create: `tests/__init__.py`
- Create: `data/corpus/.gitkeep`
- Create: `data/vectors/.gitkeep`
- Create: `docs/authors/.gitkeep`

**Step 1: 创建配置模块**

```python
# src/style_cloner/config.py
"""Configuration management for style cloner."""
import os
from dataclasses import dataclass
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

@dataclass(frozen=True)
class Config:
    openai_api_key: str = os.getenv("OPENAI_API_KEY", "")
    anthropic_api_key: str = os.getenv("ANTHROPIC_API_KEY", "")
    chroma_db_path: str = os.getenv("CHROMA_DB_PATH", "./data/chroma_db")
    default_model: str = os.getenv("DEFAULT_MODEL", "gpt-4-turbo-preview")
    embedding_model: str = os.getenv("EMBEDDING_MODEL", "text-embedding-3-small")
    
    @property
    def data_dir(self) -> Path:
        return Path("./data")
    
    @property
    def corpus_dir(self) -> Path:
        return self.data_dir / "corpus"
    
    @property
    def vectors_dir(self) -> Path:
        return self.data_dir / "vectors"

CONFIG = Config()
```

**Step 2: Commit**

```bash
git add src/ tests/ data/ docs/
git commit -m "feat: create project structure and config module"
```

---

## 📥 Phase 2: 语料采集与预处理

### Task 3: 文章采集器 (Corpus Collector)

**Files:**
- Create: `src/style_cloner/corpus/__init__.py`
- Create: `src/style_cloner/corpus/collector.py`
- Test: `tests/corpus/test_collector.py`

**Step 1: 编写采集器接口**

```python
# src/style_cloner/corpus/collector.py
"""Article collection and loading utilities."""
from abc import ABC, abstractmethod
from dataclasses import dataclass
from pathlib import Path
from typing import List, Optional
import json

@dataclass
class Article:
    """Represents a single article with metadata."""
    title: str
    content: str
    author: str
    source: str  # file_path or URL
    word_count: int
    publish_date: Optional[str] = None
    category: Optional[str] = None
    tags: List[str] = None

class BaseCollector(ABC):
    """Abstract base class for article collectors."""
    
    @abstractmethod
    def collect(self, source: str, **kwargs) -> List[Article]:
        """Collect articles from source."""
        pass

class FileCollector(BaseCollector):
    """Collect articles from local files."""
    
    SUPPORTED_FORMATS = {".txt", ".md", ".json", ".html"}
    
    def collect(self, source: str, **kwargs) -> List[Article]:
        """
        Collect articles from directory or file.
        
        Args:
            source: Path to file or directory
            author: Author name (required)
        """
        path = Path(source)
        author = kwargs.get("author", "Unknown")
        articles = []
        
        if path.is_file():
            articles.append(self._parse_file(path, author))
        elif path.is_dir():
            for file_path in path.rglob("*"):
                if file_path.suffix in self.SUPPORTED_FORMATS:
                    try:
                        articles.append(self._parse_file(file_path, author))
                    except Exception as e:
                        print(f"Error parsing {file_path}: {e}")
        
        return articles
    
    def _parse_file(self, path: Path, author: str) -> Article:
        """Parse a single file into Article."""
        content = path.read_text(encoding="utf-8")
        
        if path.suffix == ".json":
            data = json.loads(content)
            return Article(
                title=data.get("title", path.stem),
                content=data.get("content", content),
                author=data.get("author", author),
                source=str(path),
                word_count=len(content.split()),
                publish_date=data.get("publish_date"),
                category=data.get("category"),
                tags=data.get("tags", [])
            )
        
        # Plain text / markdown
        lines = content.split("\n")
        title = lines[0].strip("# ") if lines else path.stem
        
        return Article(
            title=title,
            content=content,
            author=author,
            source=str(path),
            word_count=len(content.split())
        )
```

**Step 2: 编写测试**

```python
# tests/corpus/test_collector.py
import pytest
from pathlib import Path
from style_cloner.corpus.collector import FileCollector, Article

@pytest.fixture
def sample_txt_file(tmp_path):
    file_path = tmp_path / "test_article.txt"
    file_path.write_text("# Test Title\nThis is test content for analysis.")
    return file_path

@pytest.fixture
def sample_json_file(tmp_path):
    file_path = tmp_path / "test_article.json"
    file_path.write_text('''{
        "title": "JSON Test",
        "content": "JSON content here",
        "author": "Test Author",
        "publish_date": "2024-01-01"
    }''')
    return file_path

def test_file_collector_txt(sample_txt_file):
    collector = FileCollector()
    articles = collector.collect(str(sample_txt_file), author="TestAuthor")
    
    assert len(articles) == 1
    assert articles[0].title == "Test Title"
    assert articles[0].author == "TestAuthor"
    assert "test content" in articles[0].content

def test_file_collector_json(sample_json_file):
    collector = FileCollector()
    articles = collector.collect(str(sample_json_file), author="OverrideAuthor")
    
    assert len(articles) == 1
    assert articles[0].title == "JSON Test"
    # JSON author should override
    assert articles[0].author == "Test Author"
```

**Step 3: 运行测试确认失败**

```bash
pytest tests/corpus/test_collector.py -v
# Expected: FAIL - module not found
```

**Step 4: 安装依赖并运行测试**

```bash
pip install -e ".[dev]"
pytest tests/corpus/test_collector.py -v
# Expected: PASS
```

**Step 5: Commit**

```bash
git add src/style_cloner/corpus/ tests/corpus/
git commit -m "feat: implement corpus collector with file support"
```

---

### Task 4: 文本预处理器 (Text Preprocessor)

**Files:**
- Create: `src/style_cloner/corpus/preprocessor.py`
- Test: `tests/corpus/test_preprocessor.py`

**Step 1: 编写预处理器**

```python
# src/style_cloner/corpus/preprocessor.py
"""Text preprocessing for style analysis."""
import re
import string
from dataclasses import dataclass
from typing import List, Dict, Any
import spacy

@dataclass
class ProcessedText:
    """Processed article with linguistic annotations."""
    original: str
    cleaned: str
    sentences: List[str]
    tokens: List[str]
    pos_tags: List[str]
    named_entities: List[Dict[str, Any]]
    sentence_lengths: List[int]
    avg_sentence_length: float
    
class TextPreprocessor:
    """Preprocess text for style analysis."""
    
    def __init__(self, load_spacy: bool = True):
        self.nlp = None
        if load_spacy:
            try:
                self.nlp = spacy.load("zh_core_web_sm")
            except OSError:
                print("Chinese model not installed. Run: python -m spacy download zh_core_web_sm")
                # Fallback to English
                self.nlp = spacy.load("en_core_web_sm")
    
    def preprocess(self, text: str) -> ProcessedText:
        """Full preprocessing pipeline."""
        cleaned = self._clean(text)
        
        if self.nlp:
            doc = self.nlp(cleaned)
            sentences = [sent.text for sent in doc.sents]
            tokens = [token.text for token in doc if not token.is_space]
            pos_tags = [token.pos_ for token in doc if not token.is_space]
            named_entities = [{"text": ent.text, "label": ent.label_} for ent in doc.ents]
        else:
            # Fallback without spacy
            sentences = self._simple_sentence_split(cleaned)
            tokens = cleaned.split()
            pos_tags = []
            named_entities = []
        
        sentence_lengths = [len(s.split()) for s in sentences]
        avg_length = sum(sentence_lengths) / len(sentence_lengths) if sentence_lengths else 0
        
        return ProcessedText(
            original=text,
            cleaned=cleaned,
            sentences=sentences,
            tokens=tokens,
            pos_tags=pos_tags,
            named_entities=named_entities,
            sentence_lengths=sentence_lengths,
            avg_sentence_length=avg_length
        )
    
    def _clean(self, text: str) -> str:
        """Basic text cleaning."""
        # Remove excessive whitespace
        text = re.sub(r'\s+', ' ', text)
        # Remove URLs
        text = re.sub(r'https?://\S+', '', text)
        # Remove markdown images
        text = re.sub(r'!\[.*?\]\(.*?\)', '', text)
        # Remove markdown links (keep text)
        text = re.sub(r'\[(.*?)\]\(.*?\)', r'\1', text)
        return text.strip()
    
    def _simple_sentence_split(self, text: str) -> List[str]:
        """Simple sentence splitting fallback."""
        # Basic sentence splitting for Chinese and English
        sentences = re.split(r'[。.！!？?]+', text)
        return [s.strip() for s in sentences if s.strip()]
```

**Step 2: 编写测试**

```python
# tests/corpus/test_preprocessor.py
import pytest
from style_cloner.corpus.preprocessor import TextPreprocessor, ProcessedText

def test_preprocessor_clean():
    preprocessor = TextPreprocessor(load_spacy=False)
    
    text = "This   has   extra   spaces. And https://example.com URLs!"
    processed = preprocessor.preprocess(text)
    
    assert "extra" in processed.cleaned
    assert "https://" not in processed.cleaned
    assert len(processed.sentences) >= 1

def test_preprocessor_markdown():
    preprocessor = TextPreprocessor(load_spacy=False)
    
    text = "Check out [this link](http://test.com) and ![image](pic.jpg)"
    processed = preprocessor.preprocess(text)
    
    assert "[this link]" not in processed.cleaned
    assert "this link" in processed.cleaned  # Text preserved
    assert "![image]" not in processed.cleaned  # Images removed

def test_preprocessor_chinese():
    preprocessor = TextPreprocessor(load_spacy=False)
    
    text = "这是第一句。这是第二句！这是第三句？"
    processed = preprocessor.preprocess(text)
    
    assert len(processed.sentences) == 3
```

**Step 3: 运行测试**

```bash
pytest tests/corpus/test_preprocessor.py -v
```

**Step 4: Commit**

```bash
git add src/style_cloner/corpus/preprocessor.py tests/corpus/test_preprocessor.py
git commit -m "feat: add text preprocessor with cleaning and segmentation"
```

---

## 🔬 Phase 3: 风格特征提取

### Task 5: 句法特征提取器 (Syntactic Analyzer)

**Files:**
- Create: `src/style_cloner/analysis/__init__.py`
- Create: `src/style_cloner/analysis/syntactic.py`
- Test: `tests/analysis/test_syntactic.py`

**Step 1: 编写句法分析器**

```python
# src/style_cloner/analysis/syntactic.py
"""Syntactic style feature extraction."""
from dataclasses import dataclass
from typing import List, Dict
import re
from collections import Counter

@dataclass
class SyntacticFeatures:
    """Syntactic style features."""
    avg_sentence_length: float
    sentence_length_variance: float
    short_sentences_ratio: float  # < 10 words
    long_sentences_ratio: float   # > 30 words
    
    # Punctuation patterns
    comma_per_sentence: float
    semicolon_usage: float
    dash_usage: float
    exclamation_ratio: float
    question_ratio: float
    
    # Sentence starters variety
    unique_starters: int
    starter_diversity: float  # unique / total
    
    # Structural patterns
    complex_sentence_ratio: float  # Multiple clauses
    parallel_structure_ratio: float
    
    # Raw data for serialization
    raw_data: Dict

class SyntacticAnalyzer:
    """Analyze syntactic patterns in text."""
    
    def analyze(self, sentences: List[str]) -> SyntacticFeatures:
        """Extract syntactic features from sentences."""
        lengths = [len(s.split()) for s in sentences]
        
        # Basic stats
        avg_length = sum(lengths) / len(lengths) if lengths else 0
        variance = self._calculate_variance(lengths, avg_length)
        
        short_ratio = sum(1 for l in lengths if l < 10) / len(lengths) if lengths else 0
        long_ratio = sum(1 for l in lengths if l > 30) / len(lengths) if lengths else 0
        
        # Punctuation analysis
        punctuation_stats = self._analyze_punctuation(sentences)
        
        # Sentence starters
        starters = [self._get_starter(s) for s in sentences]
        starter_counter = Counter(starters)
        unique_starters = len(starter_counter)
        starter_diversity = unique_starters / len(sentences) if sentences else 0
        
        # Structural patterns
        complex_ratio = self._detect_complex_sentences(sentences)
        parallel_ratio = self._detect_parallel_structure(sentences)
        
        raw_data = {
            "sentence_lengths": lengths,
            "starters": dict(starter_counter.most_common(20)),
            "punctuation": punctuation_stats
        }
        
        return SyntacticFeatures(
            avg_sentence_length=avg_length,
            sentence_length_variance=variance,
            short_sentences_ratio=short_ratio,
            long_sentences_ratio=long_ratio,
            comma_per_sentence=punctuation_stats.get("commas", 0),
            semicolon_usage=punctuation_stats.get("semicolons", 0),
            exclamation_ratio=punctuation_stats.get("exclamations", 0),
            question_ratio=punctuation_stats.get("questions", 0),
            dash_usage=punctuation_stats.get("dashes", 0),
            unique_starters=unique_starters,
            starter_diversity=starter_diversity,
            complex_sentence_ratio=complex_ratio,
            parallel_structure_ratio=parallel_ratio,
            raw_data=raw_data
        )
    
    def _calculate_variance(self, values: List[int], mean: float) -> float:
        """Calculate variance."""
        if not values:
            return 0
        return sum((x - mean) ** 2 for x in values) / len(values)
    
    def _analyze_punctuation(self, sentences: List[str]) -> Dict[str, float]:
        """Analyze punctuation usage per sentence."""
        counts = Counter()
        
        for sent in sentences:
            counts["commas"] += sent.count(",") + sent.count("，")
            counts["semicolons"] += sent.count(";") + sent.count("；")
            counts["colons"] += sent.count(":") + sent.count("：")
            counts["dashes"] += sent.count("—") + sent.count("-")
            counts["exclamations"] += sent.count("!") + sent.count("！")
            counts["questions"] += sent.count("?") + sent.count("？")
        
        n = len(sentences) if sentences else 1
        return {k: v / n for k, v in counts.items()}
    
    def _get_starter(self, sentence: str) -> str:
        """Extract sentence starter (first 2-3 words)."""
        words = sentence.split()[:3]
        return " ".join(words).lower().strip(string.punctuation)
    
    def _detect_complex_sentences(self, sentences: List[str]) -> float:
        """Detect complex sentences with multiple clauses."""
        complex_markers = ["因为", "所以", "虽然", "但是", "如果", "那么", 
                          "and", "but", "or", "so", "if", "because"]
        
        complex_count = 0
        for sent in sentences:
            marker_count = sum(1 for m in complex_markers if m in sent.lower())
            if marker_count >= 2:
                complex_count += 1
        
        return complex_count / len(sentences) if sentences else 0
    
    def _detect_parallel_structure(self, sentences: List[str]) -> float:
        """Detect parallel grammatical structures."""
        # Simple heuristic: repeated patterns
        parallel_count = 0
        for sent in sentences:
            # Look for "X and X", "X, X, and X" patterns
            if re.search(r'(\w+)(\s+and\s+\1|\s*,\s+\1)', sent.lower()):
                parallel_count += 1
        
        return parallel_count / len(sentences) if sentences else 0
```

**Step 2: 编写测试**

```python
# tests/analysis/test_syntactic.py
import pytest
from style_cloner.analysis.syntactic import SyntacticAnalyzer, SyntacticFeatures

class TestSyntacticAnalyzer:
    def setup_method(self):
        self.analyzer = SyntacticAnalyzer()
    
    def test_avg_sentence_length(self):
        sentences = ["Short.", "This is a medium length sentence.", "This is a very long sentence with many words in it for testing."]
        features = self.analyzer.analyze(sentences)
        
        assert features.avg_sentence_length > 0
        assert features.short_sentences_ratio > 0  # "Short." is short
    
    def test_punctuation_analysis(self):
        sentences = ["Hello, world!", "How are you?", "Test; test; test."]
        features = self.analyzer.analyze(sentences)
        
        assert features.comma_per_sentence >= 0
        assert features.question_ratio > 0
        assert features.exclamation_ratio > 0
    
    def test_sentence_starters(self):
        sentences = ["The cat sat.", "The dog ran.", "The bird flew.", "However, it rained."]
        features = self.analyzer.analyze(sentences)
        
        assert features.unique_starters >= 1
        assert features.starter_diversity > 0
```

**Step 3: 运行测试**

```bash
pytest tests/analysis/test_syntactic.py -v
```

**Step 4: Commit**

```bash
git add src/style_cloner/analysis/syntactic.py tests/analysis/test_syntactic.py
git commit -m "feat: implement syntactic style analyzer"
```

---

### Task 6: 词汇特征提取器 (Lexical Analyzer)

**Files:**
- Create: `src/style_cloner/analysis/lexical.py`
- Test: `tests/analysis/test_lexical.py`

**Step 1: 编写词汇分析器**

```python
# src/style_cloner/analysis/lexical.py
"""Lexical and vocabulary style feature extraction."""
from dataclasses import dataclass
from typing import List, Dict, Set
from collections import Counter
import math

@dataclass
class LexicalFeatures:
    """Lexical style features."""
    # Vocabulary richness
    total_words: int
    unique_words: int
    type_token_ratio: float  # TTR: unique / total
    
    # Word length distribution
    avg_word_length: float
    short_words_ratio: float   # 1-4 chars
    medium_words_ratio: float  # 5-8 chars
    long_words_ratio: float    # 9+ chars
    
    # Frequency patterns
    most_common_words: List[tuple]  # (word, count)
    hapax_legomena_ratio: float  # Words appearing only once
    
    # Function vs content words
    function_word_ratio: float
    content_word_ratio: float
    
    # Character usage
    character_diversity: float
    
    # Domain indicators
    raw_data: Dict

class LexicalAnalyzer:
    """Analyze lexical patterns and vocabulary usage."""
    
    FUNCTION_WORDS = {
        # English
        "the", "a", "an", "and", "or", "but", "in", "on", "at", "to", "for",
        "of", "with", "by", "from", "as", "is", "was", "are", "were", "be",
        "been", "have", "has", "had", "do", "does", "did", "will", "would",
        "could", "should", "may", "might", "can", "this", "that", "these",
        "those", "i", "you", "he", "she", "it", "we", "they", "my", "your",
        "his", "her", "its", "our", "their",
        # Chinese
        "的", "了", "在", "是", "我", "有", "和", "就", "不", "人", "都",
        "一", "一个", "上", "也", "很", "到", "说", "要", "去", "你", "会",
        "着", "没有", "看", "好", "自己", "这"
    }
    
    def analyze(self, tokens: List[str]) -> LexicalFeatures:
        """Extract lexical features from tokens."""
        if not tokens:
            return LexicalFeatures(
                total_words=0, unique_words=0, type_token_ratio=0,
                avg_word_length=0, short_words_ratio=0, medium_words_ratio=0,
                long_words_ratio=0, most_common_words=[], hapax_legomena_ratio=0,
                function_word_ratio=0, content_word_ratio=0, character_diversity=0,
                raw_data={}
            )
        
        total = len(tokens)
        
        # Word frequency
        word_counts = Counter(tokens)
        unique = len(word_counts)
        ttr = unique / total if total > 0 else 0
        
        # Word length analysis
        word_lengths = [len(w) for w in tokens]
        avg_length = sum(word_lengths) / len(word_lengths)
        short_ratio = sum(1 for l in word_lengths if 1 <= l <= 4) / len(word_lengths)
        medium_ratio = sum(1 for l in word_lengths if 5 <= l <= 8) / len(word_lengths)
        long_ratio = sum(1 for l in word_lengths if l >= 9) / len(word_lengths)
        
        # Hapax legomena (words appearing once)
        hapax_count = sum(1 for count in word_counts.values() if count == 1)
        hapax_ratio = hapax_count / unique if unique > 0 else 0
        
        # Function vs content words
        function_count = sum(1 for w in tokens if w.lower() in self.FUNCTION_WORDS)
        function_ratio = function_count / total
        
        # Character diversity (for Chinese analysis)
        all_chars = "".join(tokens)
        unique_chars = len(set(all_chars))
        char_diversity = unique_chars / len(all_chars) if all_chars else 0
        
        raw_data = {
            "word_frequency": dict(word_counts.most_common(50)),
            "word_lengths": word_lengths,
            "character_set": list(set(all_chars))
        }
        
        return LexicalFeatures(
            total_words=total,
            unique_words=unique,
            type_token_ratio=ttr,
            avg_word_length=avg_length,
            short_words_ratio=short_ratio,
            medium_words_ratio=medium_ratio,
            long_words_ratio=long_ratio,
            most_common_words=word_counts.most_common(20),
            hapax_legomena_ratio=hapax_ratio,
            function_word_ratio=function_ratio,
            content_word_ratio=1 - function_ratio,
            character_diversity=char_diversity,
            raw_data=raw_data
        )
```

**Step 2: 编写测试**

```python
# tests/analysis/test_lexical.py
import pytest
from style_cloner.analysis.lexical import LexicalAnalyzer, LexicalFeatures

class TestLexicalAnalyzer:
    def setup_method(self):
        self.analyzer = LexicalAnalyzer()
    
    def test_basic_analysis(self):
        tokens = ["the", "cat", "sat", "on", "the", "mat"]
        features = self.analyzer.analyze(tokens)
        
        assert features.total_words == 6
        assert features.unique_words == 5  # "the" appears twice
        assert features.type_token_ratio == 5/6
    
    def test_word_length_distribution(self):
        tokens = ["a", "cat", "elephant", "extraordinarily"]
        features = self.analyzer.analyze(tokens)
        
        assert features.short_words_ratio > 0  # "a", "cat"
        assert features.long_words_ratio > 0   # "extraordinarily"
    
    def test_function_words(self):
        tokens = ["the", "a", "cat", "sat", "on", "mat"]
        features = self.analyzer.analyze(tokens)
        
        # "the", "a", "on" are function words
        assert features.function_word_ratio > 0.4
        assert features.content_word_ratio < 0.6
```

**Step 3: 运行测试**

```bash
pytest tests/analysis/test_lexical.py -v
```

**Step 4: Commit**

```bash
git add src/style_cloner/analysis/lexical.py tests/analysis/test_lexical.py
git commit -m "feat: implement lexical analyzer with TTR and word distribution"
```
