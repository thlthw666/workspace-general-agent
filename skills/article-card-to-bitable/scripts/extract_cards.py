#!/usr/bin/env python3
import argparse
import datetime as dt
import json
import os
import re
import sys
import urllib.error
import urllib.request
from pathlib import Path
from typing import Dict, List, Optional, Tuple

TZ_SHANGHAI = dt.timezone(dt.timedelta(hours=8))
TITLE_KEYS = [
    "卡片标题",
    "术语名称",
    "人物姓名",
    "实例标题",
    "技巧名称",
    "目标行动",
    "标的",
    "核心主题",
    "主题",
]
SUMMARY_HINTS = [
    "核心定义",
    "反常识点",
    "核心内容",
    "印证的观点",
    "核心思想/成就",
    "目标行动",
    "机会",
    "核心诠释",
    "核心身份",
    "普遍常识",
]
IGNORE_KEYS = {"出处", "来源", "作者/出处", "原文链接"}
SPECIAL_KEYS = ["知识网链接", "出处", "来源", "作者/出处"]
HEADER_RE = re.compile(r"^\s*\*\*(.+?)\*\*\s*[：:]\s*(.*)$")
CARD_TYPE_RE = re.compile(r"^\s*【([^】]+)】\s*(.*)$")


def read_text(path: str) -> str:
    return Path(path).read_text(encoding="utf-8")


def write_json(path: str, payload: dict) -> None:
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    Path(path).write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")


def strip_code_fences(text: str) -> str:
    text = text.strip()
    if text.startswith("```") and text.endswith("```"):
        lines = text.splitlines()
        if len(lines) >= 2:
            return "\n".join(lines[1:-1]).strip()
    return text


def normalize_text(text: str) -> str:
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def ensure_chat_endpoint(base_url: str) -> str:
    base = base_url.rstrip("/")
    if base.endswith("/chat/completions"):
        return base
    return f"{base}/chat/completions"


def render_prompt(template: str, input_text: str) -> str:
    return template.replace("{{USER_INPUT_TEXT}}", input_text)


def extract_content_from_message(message_content):
    if isinstance(message_content, str):
        return message_content
    if isinstance(message_content, list):
        parts = []
        for item in message_content:
            if isinstance(item, dict) and item.get("type") == "text":
                parts.append(item.get("text", ""))
        return "\n".join(parts)
    return str(message_content)


def call_openai_compat(prompt: str, model: str, api_key: str, base_url: str, temperature: float = 0.2) -> dict:
    endpoint = ensure_chat_endpoint(base_url)
    payload = {
        "model": model,
        "temperature": temperature,
        "messages": [{"role": "user", "content": prompt}],
    }
    data = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(
        endpoint,
        data=data,
        headers={
            "Content-Type": "application/json",
            "Authorization": f"Bearer {api_key}",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=180) as resp:
            raw = resp.read().decode("utf-8")
            return json.loads(raw)
    except urllib.error.HTTPError as exc:
        body = exc.read().decode("utf-8", errors="ignore")
        raise RuntimeError(f"HTTP {exc.code}: {body}") from exc
    except urllib.error.URLError as exc:
        raise RuntimeError(f"Request failed: {exc}") from exc


def parse_published_time(raw: str) -> Optional[int]:
    if not raw:
        return None
    s = raw.strip()
    iso_candidate = s.replace("Z", "+00:00")
    try:
        ts = dt.datetime.fromisoformat(iso_candidate)
        if ts.tzinfo is None:
            ts = ts.replace(tzinfo=TZ_SHANGHAI)
        return int(ts.timestamp() * 1000)
    except ValueError:
        pass

    nums = re.findall(r"\d+", s)
    if len(nums) >= 3:
        year, month, day = map(int, nums[:3])
        hour = int(nums[3]) if len(nums) >= 4 else 0
        minute = int(nums[4]) if len(nums) >= 5 else 0
        second = int(nums[5]) if len(nums) >= 6 else 0
        try:
            ts = dt.datetime(year, month, day, hour, minute, second, tzinfo=TZ_SHANGHAI)
            return int(ts.timestamp() * 1000)
        except ValueError:
            return None
    return None


def default_today_midnight_ms() -> int:
    now = dt.datetime.now(TZ_SHANGHAI)
    start = dt.datetime(now.year, now.month, now.day, tzinfo=TZ_SHANGHAI)
    return int(start.timestamp() * 1000)


def split_card_type(text: str) -> Tuple[str, str]:
    text = normalize_text(strip_code_fences(text))
    first_line, _, rest = text.partition("\n")
    match = CARD_TYPE_RE.match(first_line)
    if match:
        card_type = match.group(1).strip()
        remainder = (match.group(2).strip() + "\n" + rest).strip()
        return card_type, remainder.strip()
    return "", text


def start_new_section(sections: List[Dict[str, str]], key: str, value: str) -> None:
    sections.append({"key": key.strip(), "value": value.strip()})


def parse_sections(body: str) -> List[Dict[str, str]]:
    sections: List[Dict[str, str]] = []
    current = None
    for raw_line in body.splitlines():
        line = raw_line.strip()
        if not line:
            if current and current["value"]:
                current["value"] += "\n"
            continue

        header = HEADER_RE.match(line)
        if header:
            key = header.group(1).strip()
            value = header.group(2).strip()
            start_new_section(sections, key, value)
            current = sections[-1]
            continue

        special = None
        for prefix in SPECIAL_KEYS:
            if line.startswith(prefix + "：") or line.startswith(prefix + ":"):
                _, _, value = line.partition("：")
                if not value and ":" in line:
                    _, _, value = line.partition(":")
                start_new_section(sections, prefix, value.strip())
                current = sections[-1]
                special = True
                break
        if special:
            continue

        if current is None:
            start_new_section(sections, "正文", line)
            current = sections[-1]
        else:
            if current["value"]:
                current["value"] += "\n" + line
            else:
                current["value"] = line
    return sections


def collapse_lines(text: str) -> str:
    parts = [part.strip() for part in text.splitlines() if part.strip()]
    return " | ".join(parts)


def pick_title(sections: List[Dict[str, str]], article_title: str, fallback_text: str) -> str:
    for wanted in TITLE_KEYS:
        for sec in sections:
            if sec["key"] == wanted and sec["value"].strip():
                return sec["value"].strip()[:200]
    if article_title:
        return article_title.strip()[:200]
    snippet = collapse_lines(fallback_text)
    return snippet[:80] if snippet else "未命名卡片"


def pick_summary(sections: List[Dict[str, str]]) -> str:
    picked = []
    for hint in SUMMARY_HINTS:
        for sec in sections:
            if sec["key"] == hint and sec["value"].strip():
                picked.append(f"{sec['key']}：{collapse_lines(sec['value'])}")
        if picked:
            break
    if not picked:
        for sec in sections:
            if sec["key"] in IGNORE_KEYS or "知识网链接" in sec["key"] or sec["key"] in TITLE_KEYS:
                continue
            if sec["value"].strip():
                picked.append(f"{sec['key']}：{collapse_lines(sec['value'])}")
            if len(picked) >= 2:
                break
    return "\n".join(picked).strip()


def pick_highlights(sections: List[Dict[str, str]], summary: str) -> str:
    items = []
    for sec in sections:
        key = sec["key"]
        if key in IGNORE_KEYS or "知识网链接" in key:
            continue
        value = collapse_lines(sec["value"])
        if not value:
            continue
        item = f"{key}：{value}"
        if item == summary:
            continue
        items.append(item)
    if not items and summary:
        return summary
    return "\n".join(items).strip()


def pick_knowledge_links(sections: List[Dict[str, str]], raw_body: str) -> str:
    for sec in sections:
        if "知识网链接" in sec["key"]:
            return collapse_lines(sec["value"])
    match = re.search(r"知识网链接[：:]\s*(.+)$", raw_body, flags=re.M | re.S)
    if match:
        return collapse_lines(match.group(1))
    return ""


def parse_card_text(card_text: str, article_title: str = "", article_url: str = "", published_time: str = "") -> dict:
    clean = normalize_text(strip_code_fences(card_text))
    card_type, body = split_card_type(clean)
    sections = parse_sections(body)
    title = pick_title(sections, article_title, body)
    summary = pick_summary(sections)
    highlights = pick_highlights(sections, summary)
    knowledge_links = pick_knowledge_links(sections, body)
    published_ms = parse_published_time(published_time) or default_today_midnight_ms()

    payload = {
        "card_type": card_type,
        "title": title,
        "summary": summary,
        "highlights": highlights,
        "knowledge_links": knowledge_links,
        "article_url": article_url,
        "published_time": published_time,
        "published_time_ms": published_ms,
        "sections": sections,
        "raw_card": clean,
        "bitable_fields": {
            "文本": title,
            "单选": "已提炼",
            "日期": published_ms,
            "卡片类型": card_type,
            "核心内容摘要": summary,
            "数据/案例/观点精华": highlights,
            "知识网链接 (求道/求适/求计/求通)": knowledge_links,
            "原文链接": article_url,
        },
    }
    return payload


def command_render_prompt(args) -> int:
    template = read_text(args.prompt_file)
    input_text = read_text(args.input)
    prompt = render_prompt(template, input_text)
    if args.output:
        Path(args.output).write_text(prompt, encoding="utf-8")
    else:
        sys.stdout.write(prompt)
    return 0


def command_extract(args) -> int:
    template = read_text(args.prompt_file)
    input_text = read_text(args.input)
    prompt = render_prompt(template, input_text)

    if args.dry_run:
        result = {
            "mode": "dry-run",
            "prompt": prompt,
            "article_title": args.article_title,
            "article_url": args.article_url,
            "published_time": args.published_time,
        }
        if args.output:
            write_json(args.output, result)
        else:
            sys.stdout.write(json.dumps(result, ensure_ascii=False, indent=2))
        return 0

    api_key = args.api_key or os.getenv("OPENAI_API_KEY")
    base_url = args.base_url or os.getenv("OPENAI_BASE_URL") or "https://api.openai.com/v1"
    model = args.model or os.getenv("OPENAI_MODEL")
    if not api_key:
        raise SystemExit("缺少 API key：请传 --api-key 或设置 OPENAI_API_KEY")
    if not model:
        raise SystemExit("缺少 model：请传 --model 或设置 OPENAI_MODEL")

    raw_response = call_openai_compat(prompt, model, api_key, base_url, temperature=args.temperature)
    choices = raw_response.get("choices") or []
    if not choices:
        raise SystemExit("模型响应缺少 choices")
    message = choices[0].get("message", {})
    card_text = extract_content_from_message(message.get("content", ""))
    parsed = parse_card_text(
        card_text,
        article_title=args.article_title,
        article_url=args.article_url,
        published_time=args.published_time,
    )
    result = {
        "prompt": prompt,
        "model": model,
        "base_url": base_url,
        "article_title": args.article_title,
        "article_url": args.article_url,
        "published_time": args.published_time,
        "card_text": parsed["raw_card"],
        "parsed": parsed,
        "raw_response": raw_response,
    }
    if args.output:
        write_json(args.output, result)
    else:
        sys.stdout.write(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


def command_parse_card(args) -> int:
    card_text = read_text(args.card_file)
    parsed = parse_card_text(
        card_text,
        article_title=args.article_title,
        article_url=args.article_url,
        published_time=args.published_time,
    )
    if args.output:
        write_json(args.output, parsed)
    else:
        sys.stdout.write(json.dumps(parsed, ensure_ascii=False, indent=2))
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Extract one knowledge card and normalize it for Feishu Bitable.")
    sub = parser.add_subparsers(dest="command", required=True)

    render_prompt_cmd = sub.add_parser("render-prompt", help="Render prompt template with article text.")
    render_prompt_cmd.add_argument("--input", required=True, help="Path to article markdown/text.")
    render_prompt_cmd.add_argument("--prompt-file", required=True, help="Prompt template path.")
    render_prompt_cmd.add_argument("--output", help="Optional output file.")
    render_prompt_cmd.set_defaults(func=command_render_prompt)

    extract_cmd = sub.add_parser("extract", help="Call an OpenAI-compatible model and parse the returned card.")
    extract_cmd.add_argument("--input", required=True, help="Path to article markdown/text.")
    extract_cmd.add_argument("--prompt-file", required=True, help="Prompt template path.")
    extract_cmd.add_argument("--article-title", default="", help="Article title.")
    extract_cmd.add_argument("--article-url", default="", help="Article URL.")
    extract_cmd.add_argument("--published-time", default="", help="Article publish time.")
    extract_cmd.add_argument("--api-key", help="OpenAI-compatible API key.")
    extract_cmd.add_argument("--base-url", help="OpenAI-compatible base url, default env OPENAI_BASE_URL or https://api.openai.com/v1")
    extract_cmd.add_argument("--model", help="OpenAI-compatible model name.")
    extract_cmd.add_argument("--temperature", type=float, default=0.2)
    extract_cmd.add_argument("--dry-run", action="store_true", help="Only render prompt; do not call the model.")
    extract_cmd.add_argument("--output", help="Output JSON path.")
    extract_cmd.set_defaults(func=command_extract)

    parse_cmd = sub.add_parser("parse-card", help="Parse a finished card into Feishu Bitable fields.")
    parse_cmd.add_argument("--card-file", required=True, help="Path to final card text/markdown.")
    parse_cmd.add_argument("--article-title", default="", help="Article title.")
    parse_cmd.add_argument("--article-url", default="", help="Article URL.")
    parse_cmd.add_argument("--published-time", default="", help="Article publish time.")
    parse_cmd.add_argument("--output", help="Output JSON path.")
    parse_cmd.set_defaults(func=command_parse_card)

    return parser


def main() -> int:
    parser = build_parser()
    args = parser.parse_args()
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
