#!/usr/bin/env python3
"""OpenClaw 模型治理脚本。

能力：
- 查看当前默认模型、代理模型、provider、alias 概览
- 设置默认模型 / 单个代理模型
- 设置默认或单个代理的 fallback 列表
- 新增 provider / 往 provider 下新增 model
- 新增或更新模型 alias
- 自动 onboarding：给定 key / base_url / model_name，先 curl 探测，再注册 provider+model，并可绑定 agent / 加入 fallback
- 会话清理：重置目标 agent 的旧 session/transcript，降低旧模型残留
- 每次写入前自动备份，写入后自动 validate，失败自动回滚
"""

from __future__ import annotations

import argparse
import copy
import difflib
import json
import os
import shutil
import subprocess
import sys
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Any


class CommandError(RuntimeError):
    pass


@dataclass
class Paths:
    config_path: Path
    backup_dir: Path
    state_dir: Path


@dataclass
class ProbeResult:
    api: str
    model_id: str
    response_code: int
    available_models: list[str]
    transport: str


def run(cmd: list[str], check: bool = True) -> subprocess.CompletedProcess:
    proc = subprocess.run(cmd, capture_output=True, text=True)
    if check and proc.returncode != 0:
        raise CommandError(f"命令失败: {' '.join(cmd)}\nSTDOUT:\n{proc.stdout}\nSTDERR:\n{proc.stderr}")
    return proc


def detect_paths() -> Paths:
    proc = run(["openclaw", "config", "file"])
    config_path = Path(proc.stdout.strip()).expanduser()
    if not config_path.exists():
        raise FileNotFoundError(f"配置文件不存在: {config_path}")
    state_dir = config_path.parent
    backup_dir = state_dir / "backups"
    backup_dir.mkdir(parents=True, exist_ok=True)
    return Paths(config_path=config_path, backup_dir=backup_dir, state_dir=state_dir)


def load_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def save_json(path: Path, data: dict[str, Any]) -> None:
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def backup_config(paths: Paths) -> Path:
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    backup_path = paths.backup_dir / f"openclaw.json.model-governor.{ts}.bak"
    shutil.copy2(paths.config_path, backup_path)
    return backup_path


def validate_config() -> None:
    run(["openclaw", "config", "validate"])


def restart_gateway() -> None:
    run(["openclaw", "gateway", "restart"])


def get_agents_root(config: dict[str, Any]) -> dict[str, Any]:
    agents = config.setdefault("agents", {})
    agents.setdefault("defaults", {})
    agents.setdefault("list", [])
    return agents


def ensure_model_block(node: dict[str, Any]) -> dict[str, Any]:
    model = node.setdefault("model", {})
    model.setdefault("fallbacks", [])
    return model


def find_agent(config: dict[str, Any], agent_id: str) -> dict[str, Any] | None:
    for agent in get_agents_root(config).get("list", []):
        if agent.get("id") == agent_id:
            return agent
    return None


def split_models(value: str | list[str] | None) -> list[str]:
    if value is None:
        return []
    if isinstance(value, list):
        raw = value
    else:
        raw = [part.strip() for part in value.split(",")]
    return [item for item in raw if item]


def coerce_bool(value: str | bool | None, default: bool = False) -> bool:
    if value is None:
        return default
    if isinstance(value, bool):
        return value
    text = value.strip().lower()
    if text in {"1", "true", "yes", "y", "on"}:
        return True
    if text in {"0", "false", "no", "n", "off"}:
        return False
    raise ValueError(f"无法解析布尔值: {value}")


def parse_headers(items: list[str]) -> dict[str, str]:
    headers: dict[str, str] = {}
    for item in items:
        if "=" not in item:
            raise ValueError(f"Header 必须是 Key=Value 形式: {item}")
        key, value = item.split("=", 1)
        headers[key.strip()] = value.strip()
    return headers


def normalize_base_url(base_url: str) -> str:
    return base_url.rstrip("/")


def curl_request(
    url: str,
    *,
    method: str = "GET",
    headers: dict[str, str] | None = None,
    json_body: dict[str, Any] | None = None,
    timeout: int = 20,
) -> tuple[int, Any, str]:
    marker = "__HTTP_CODE__:"
    cmd = [
        "curl",
        "-sS",
        "-L",
        "--max-time",
        str(timeout),
        "-X",
        method,
        url,
        "-w",
        f"\\n{marker}%{{http_code}}",
    ]
    for key, value in (headers or {}).items():
        cmd.extend(["-H", f"{key}: {value}"])
    if json_body is not None:
        cmd.extend(["-H", "Content-Type: application/json", "--data-raw", json.dumps(json_body, ensure_ascii=False)])

    proc = subprocess.run(cmd, capture_output=True, text=True)
    text = proc.stdout or ""
    if proc.returncode != 0 and marker not in text:
        raise CommandError(f"curl 失败: {' '.join(cmd[:6])} ...\nSTDERR:\n{proc.stderr}")
    if marker not in text:
        raise CommandError(f"未获取到 HTTP 状态码: {url}\n输出:\n{text}\n错误:\n{proc.stderr}")

    body, code_text = text.rsplit(marker, 1)
    code = int(code_text.strip() or 0)
    body = body.strip()
    parsed: Any = None
    if body:
        try:
            parsed = json.loads(body)
        except json.JSONDecodeError:
            parsed = body
    return code, parsed, body


def fetch_models_openai(base_url: str, api_key: str) -> list[str]:
    code, parsed, _ = curl_request(
        f"{normalize_base_url(base_url)}/models",
        headers={"Authorization": f"Bearer {api_key}"},
    )
    if code != 200 or not isinstance(parsed, dict):
        return []
    data = parsed.get("data")
    if not isinstance(data, list):
        return []
    return [item.get("id") for item in data if isinstance(item, dict) and item.get("id")]


def fetch_models_anthropic(base_url: str, api_key: str) -> list[str]:
    code, parsed, _ = curl_request(
        f"{normalize_base_url(base_url)}/models",
        headers={
            "x-api-key": api_key,
            "anthropic-version": "2023-06-01",
        },
    )
    if code != 200 or not isinstance(parsed, dict):
        return []
    data = parsed.get("data")
    if not isinstance(data, list):
        return []
    return [item.get("id") for item in data if isinstance(item, dict) and item.get("id")]


def resolve_model_match(requested: str, available: list[str]) -> str:
    if not available:
        return requested
    if requested in available:
        return requested

    lower_map = {item.lower(): item for item in available}
    if requested.lower() in lower_map:
        return lower_map[requested.lower()]

    normalized = requested.lower().replace("_", "-").replace(" ", "")
    contains = [item for item in available if normalized in item.lower().replace("_", "-").replace(" ", "")]
    if len(contains) == 1:
        return contains[0]

    close = difflib.get_close_matches(requested, available, n=5, cutoff=0.45)
    if len(close) == 1:
        return close[0]

    candidates = contains or close or available[:10]
    raise ValueError(
        "模型名称未能唯一匹配。你给的是: "
        f"{requested}；候选: {', '.join(candidates)}"
    )


def probe_openai_responses(base_url: str, api_key: str, model_id: str) -> tuple[bool, int]:
    code, _, _ = curl_request(
        f"{normalize_base_url(base_url)}/responses",
        method="POST",
        headers={
            "Authorization": f"Bearer {api_key}",
            "OpenAI-Beta": "responses=v1",
        },
        json_body={
            "model": model_id,
            "input": "ping",
            "max_output_tokens": 16,
        },
    )
    return code == 200, code


def probe_openai_chat(base_url: str, api_key: str, model_id: str) -> tuple[bool, int]:
    code, _, _ = curl_request(
        f"{normalize_base_url(base_url)}/chat/completions",
        method="POST",
        headers={"Authorization": f"Bearer {api_key}"},
        json_body={
            "model": model_id,
            "messages": [{"role": "user", "content": "ping"}],
            "max_tokens": 16,
        },
    )
    return code == 200, code


def probe_anthropic_messages(base_url: str, api_key: str, model_id: str) -> tuple[bool, int]:
    code, _, _ = curl_request(
        f"{normalize_base_url(base_url)}/messages",
        method="POST",
        headers={
            "x-api-key": api_key,
            "anthropic-version": "2023-06-01",
        },
        json_body={
            "model": model_id,
            "max_tokens": 16,
            "messages": [{"role": "user", "content": "ping"}],
        },
    )
    return code == 200, code


def probe_model(base_url: str, api_key: str, requested_model: str, preferred_api: str | None = None) -> ProbeResult:
    available_openai = fetch_models_openai(base_url, api_key)
    available_anthropic = fetch_models_anthropic(base_url, api_key)
    available = available_openai or available_anthropic
    model_id = resolve_model_match(requested_model, available)

    ordered_apis = [preferred_api] if preferred_api else []
    for api in ["openai-responses", "openai-completions", "anthropic-messages"]:
        if api not in ordered_apis:
            ordered_apis.append(api)

    attempts: list[tuple[str, bool, int]] = []
    for api in ordered_apis:
        if api == "openai-responses":
            ok, code = probe_openai_responses(base_url, api_key, model_id)
            attempts.append((api, ok, code))
            if ok:
                return ProbeResult(api=api, model_id=model_id, response_code=code, available_models=available, transport="responses")
        elif api == "openai-completions":
            ok, code = probe_openai_chat(base_url, api_key, model_id)
            attempts.append((api, ok, code))
            if ok:
                return ProbeResult(api=api, model_id=model_id, response_code=code, available_models=available, transport="chat.completions")
        elif api == "anthropic-messages":
            ok, code = probe_anthropic_messages(base_url, api_key, model_id)
            attempts.append((api, ok, code))
            if ok:
                return ProbeResult(api=api, model_id=model_id, response_code=code, available_models=available, transport="messages")

    attempts_text = ", ".join(f"{api}:{code}" for api, _, code in attempts)
    raise RuntimeError(f"所有协议探针都失败了。model={model_id}，尝试结果：{attempts_text}")


def summary(config: dict[str, Any]) -> None:
    models = config.get("models", {})
    providers = models.get("providers", {})
    agents = get_agents_root(config)
    defaults = ensure_model_block(agents.setdefault("defaults", {}))

    print("== Default ==")
    print(f"primary: {defaults.get('primary', 'N/A')}")
    print(f"fallbacks: {', '.join(defaults.get('fallbacks', [])) or '-'}")

    alias_map = agents.get("defaults", {}).get("models", {})
    print("\n== Aliases ==")
    if alias_map:
        for model_id, meta in sorted(alias_map.items()):
            alias = meta.get("alias") if isinstance(meta, dict) else None
            if alias:
                print(f"- {alias} -> {model_id}")
    else:
        print("- (none)")

    print("\n== Agents ==")
    for agent in agents.get("list", []):
        model = ensure_model_block(agent)
        print(f"- {agent.get('id', 'N/A')}: {model.get('primary', 'N/A')}")
        print(f"  fallbacks: {', '.join(model.get('fallbacks', [])) or '-'}")

    print("\n== Providers ==")
    for provider_name, provider in providers.items():
        model_count = len(provider.get("models", [])) if isinstance(provider, dict) else 0
        api = provider.get("api", "N/A") if isinstance(provider, dict) else "N/A"
        print(f"- {provider_name}: api={api}, models={model_count}")


def set_default_model(config: dict[str, Any], model_id: str) -> None:
    defaults = ensure_model_block(get_agents_root(config).setdefault("defaults", {}))
    defaults["primary"] = model_id


def set_agent_model(config: dict[str, Any], agent_id: str, model_id: str) -> None:
    agent = find_agent(config, agent_id)
    if not agent:
        raise KeyError(f"未找到代理: {agent_id}")
    model = ensure_model_block(agent)
    model["primary"] = model_id


def set_fallbacks(config: dict[str, Any], scope: str, model_ids: list[str], agent_id: str | None = None) -> None:
    if scope == "default":
        model = ensure_model_block(get_agents_root(config).setdefault("defaults", {}))
    else:
        if not agent_id:
            raise ValueError("scope=agent 时必须提供 --agent")
        agent = find_agent(config, agent_id)
        if not agent:
            raise KeyError(f"未找到代理: {agent_id}")
        model = ensure_model_block(agent)
    model["fallbacks"] = model_ids


def add_alias(config: dict[str, Any], model_id: str, alias: str) -> None:
    defaults = get_agents_root(config).setdefault("defaults", {})
    model_aliases = defaults.setdefault("models", {})
    current = model_aliases.get(model_id, {})
    if not isinstance(current, dict):
        current = {}
    current["alias"] = alias
    model_aliases[model_id] = current


def ensure_provider(
    config: dict[str, Any],
    provider_name: str,
    base_url: str,
    api: str,
    api_key: str | None,
    auth: str | None,
    auth_header: bool | None,
    headers: dict[str, str],
    replace: bool,
) -> None:
    models_root = config.setdefault("models", {})
    providers = models_root.setdefault("providers", {})
    existing = providers.get(provider_name)

    if existing is not None and not isinstance(existing, dict):
        raise ValueError(f"provider 结构异常: {provider_name}")

    if existing is not None and not replace:
        existing_base = existing.get("baseUrl")
        existing_api = existing.get("api")
        if existing_base != base_url or existing_api != api:
            raise KeyError(f"provider 已存在且配置不一致: {provider_name}；如需覆盖请加 --replace-provider")
        if api_key is not None:
            existing["apiKey"] = api_key
        if auth is not None:
            existing["auth"] = auth
        if auth_header is not None:
            existing["authHeader"] = auth_header
        if headers:
            merged = existing.get("headers", {}) if isinstance(existing.get("headers"), dict) else {}
            merged.update(headers)
            existing["headers"] = merged
        return

    provider: dict[str, Any] = {
        "baseUrl": base_url,
        "api": api,
        "models": existing.get("models", []) if existing else [],
    }
    if api_key is not None:
        provider["apiKey"] = api_key
    if auth is not None:
        provider["auth"] = auth
    if auth_header is not None:
        provider["authHeader"] = auth_header
    if headers:
        provider["headers"] = headers
    providers[provider_name] = provider


def add_model_to_provider(
    config: dict[str, Any],
    provider_name: str,
    model_id: str,
    name: str,
    api: str | None,
    reasoning: bool,
    inputs: list[str],
    context_window: int,
    max_tokens: int,
    replace: bool,
) -> None:
    providers = config.setdefault("models", {}).setdefault("providers", {})
    provider = providers.get(provider_name)
    if not isinstance(provider, dict):
        raise KeyError(f"未找到 provider: {provider_name}")
    models = provider.setdefault("models", [])
    existing = next((m for m in models if m.get("id") == model_id), None)
    entry = {
        "id": model_id,
        "name": name,
        "reasoning": reasoning,
        "input": inputs,
        "cost": {
            "input": 0,
            "output": 0,
            "cacheRead": 0,
            "cacheWrite": 0,
        },
        "contextWindow": context_window,
        "maxTokens": max_tokens,
        "api": api or provider.get("api"),
    }
    if existing is not None:
        if not replace:
            # 已存在时默认视为幂等成功
            existing.update(entry)
            return
        existing.clear()
        existing.update(entry)
    else:
        models.append(entry)


def add_fallback_model(config: dict[str, Any], scope: str, model_id: str, agent_id: str | None = None) -> None:
    if scope == "default":
        model = ensure_model_block(get_agents_root(config).setdefault("defaults", {}))
    else:
        if not agent_id:
            raise ValueError("scope=agent 时必须提供 --agent")
        agent = find_agent(config, agent_id)
        if not agent:
            raise KeyError(f"未找到代理: {agent_id}")
        model = ensure_model_block(agent)
    fallbacks = model.setdefault("fallbacks", [])
    if model_id not in fallbacks:
        fallbacks.append(model_id)


def session_store_dir(paths: Paths, agent_id: str) -> Path:
    return paths.state_dir / "agents" / agent_id / "sessions"


def reset_agent_sessions(paths: Paths, agent_id: str, scope: str = "main", dry_run: bool = False) -> list[str]:
    sessions_dir = session_store_dir(paths, agent_id)
    registry_path = sessions_dir / "sessions.json"
    if not registry_path.exists():
        return [f"ℹ️ 未找到 {agent_id} 的 sessions.json，跳过会话清理"]

    registry = load_json(registry_path)
    prefix = f"agent:{agent_id}:"
    if scope == "main":
        targets = [f"agent:{agent_id}:main"] if f"agent:{agent_id}:main" in registry else []
    else:
        targets = [key for key in registry if key.startswith(prefix)]

    if not targets:
        return [f"ℹ️ {agent_id} 没有命中的会话，跳过清理"]

    ts = datetime.now().strftime("%Y-%m-%dT%H-%M-%S.%fZ")
    actions: list[str] = []
    new_registry = dict(registry)

    if not dry_run:
        backup_path = sessions_dir / f"sessions.json.bak-{datetime.now().strftime('%Y%m%d-%H%M%S')}"
        shutil.copy2(registry_path, backup_path)
        actions.append(f"备份会话索引: {backup_path}")

    for key in targets:
        meta = registry.get(key, {}) if isinstance(registry.get(key), dict) else {}
        session_file_raw = meta.get("sessionFile")
        session_id = meta.get("sessionId")
        session_file = Path(session_file_raw) if session_file_raw else (sessions_dir / f"{session_id}.jsonl" if session_id else None)
        lock_file = Path(str(session_file) + ".lock") if session_file else None

        if session_file and session_file.exists():
            target = session_file.with_name(session_file.name + f".reset.{ts}")
            actions.append(f"重置 transcript: {session_file.name} -> {target.name}")
            if not dry_run:
                shutil.move(session_file, target)
        if lock_file and lock_file.exists():
            target_lock = lock_file.with_name(lock_file.name + f".reset.{ts}")
            actions.append(f"重置锁文件: {lock_file.name} -> {target_lock.name}")
            if not dry_run:
                shutil.move(lock_file, target_lock)

        if key in new_registry:
            new_registry.pop(key, None)
            actions.append(f"移除会话索引: {key}")

    if not dry_run:
        save_json(registry_path, new_registry)

    return actions


def apply_write(paths: Paths, new_config: dict[str, Any], dry_run: bool, restart: bool) -> None:
    if dry_run:
        print("ℹ️ dry-run：已生成新配置，但未写入磁盘。")
        return

    backup = backup_config(paths)
    original_text = paths.config_path.read_text(encoding="utf-8")
    try:
        save_json(paths.config_path, new_config)
        validate_config()
    except Exception:
        paths.config_path.write_text(original_text, encoding="utf-8")
        print(f"❌ 变更失败，已回滚。备份保留在: {backup}", file=sys.stderr)
        raise

    print(f"✅ 已写入配置，备份: {backup}")
    print("✅ 配置校验通过")
    if restart:
        restart_gateway()
        print("✅ Gateway 已重启")
    else:
        print("ℹ️ 如需立即生效，请执行: openclaw gateway restart")


def resolve_api_key(args: argparse.Namespace) -> str | None:
    if getattr(args, "api_key", None):
        return args.api_key
    env_name = getattr(args, "api_key_env", None)
    if env_name:
        value = os.environ.get(env_name)
        if value is None:
            raise KeyError(f"环境变量未设置: {env_name}")
        return value
    return None


def onboard_model(paths: Paths, config: dict[str, Any], args: argparse.Namespace) -> tuple[dict[str, Any], ProbeResult, list[str]]:
    api_key = resolve_api_key(args)
    if not api_key:
        raise ValueError("onboard 必须提供 --api-key 或 --api-key-env")

    base_url = normalize_base_url(args.base_url)
    probe = probe_model(base_url, api_key, args.model_name, args.api)
    full_model_id = f"{args.provider}/{probe.model_id}"

    new_config = copy.deepcopy(config)
    ensure_provider(
        new_config,
        provider_name=args.provider,
        base_url=base_url,
        api=probe.api,
        api_key=api_key,
        auth=args.auth,
        auth_header=coerce_bool(args.auth_header) if args.auth_header is not None else None,
        headers=parse_headers(args.header),
        replace=args.replace_provider,
    )
    add_model_to_provider(
        new_config,
        provider_name=args.provider,
        model_id=probe.model_id,
        name=args.model_label or probe.model_id,
        api=probe.api,
        reasoning=coerce_bool(args.reasoning),
        inputs=split_models(args.input),
        context_window=args.context_window,
        max_tokens=args.max_tokens,
        replace=args.replace_model,
    )

    actions = [
        f"探针协议: {probe.api} ({probe.transport}) HTTP {probe.response_code}",
        f"匹配模型: {args.model_name} -> {probe.model_id}",
        f"注册模型全名: {full_model_id}",
    ]

    if args.bind_agent:
        set_agent_model(new_config, args.bind_agent, full_model_id)
        actions.append(f"绑定代理主模型: {args.bind_agent} -> {full_model_id}")

    if args.add_fallback:
        scope = args.add_fallback
        add_fallback_model(new_config, scope=scope, model_id=full_model_id, agent_id=args.bind_agent if scope == "agent" else None)
        if scope == "agent":
            actions.append(f"加入代理 fallback: {args.bind_agent} += {full_model_id}")
        else:
            actions.append(f"加入默认 fallback: {full_model_id}")

    return new_config, probe, actions


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="OpenClaw 模型治理脚本")
    sub = parser.add_subparsers(dest="command", required=True)

    sub.add_parser("summary", help="查看当前模型治理概览")

    p = sub.add_parser("set-default", help="设置默认主模型")
    p.add_argument("--model", required=True)
    p.add_argument("--restart", action="store_true")
    p.add_argument("--dry-run", action="store_true")

    p = sub.add_parser("set-agent", help="设置单个代理主模型")
    p.add_argument("--agent", required=True)
    p.add_argument("--model", required=True)
    p.add_argument("--restart", action="store_true")
    p.add_argument("--dry-run", action="store_true")
    p.add_argument("--cleanup-sessions", choices=["main", "all"], default=None)

    p = sub.add_parser("set-fallbacks", help="设置默认或单个代理 fallback 列表")
    p.add_argument("--scope", choices=["default", "agent"], required=True)
    p.add_argument("--agent")
    p.add_argument("--models", required=True, help="逗号分隔的模型列表")
    p.add_argument("--restart", action="store_true")
    p.add_argument("--dry-run", action="store_true")
    p.add_argument("--cleanup-sessions", choices=["main", "all"], default=None)

    p = sub.add_parser("add-alias", help="新增或更新模型 alias")
    p.add_argument("--model", required=True)
    p.add_argument("--alias", required=True)
    p.add_argument("--dry-run", action="store_true")

    p = sub.add_parser("add-provider", help="新增 provider")
    p.add_argument("--provider", required=True)
    p.add_argument("--base-url", required=True)
    p.add_argument("--api", required=True, help="如 openai-completions / openai-responses / anthropic-messages")
    p.add_argument("--api-key")
    p.add_argument("--api-key-env")
    p.add_argument("--auth")
    p.add_argument("--auth-header", choices=["true", "false"])
    p.add_argument("--header", action="append", default=[])
    p.add_argument("--replace", action="store_true")
    p.add_argument("--dry-run", action="store_true")

    p = sub.add_parser("add-model", help="往 provider 下新增 model")
    p.add_argument("--provider", required=True)
    p.add_argument("--model-id", required=True)
    p.add_argument("--name", required=True)
    p.add_argument("--api")
    p.add_argument("--reasoning", choices=["true", "false"], default="false")
    p.add_argument("--input", default="text,image")
    p.add_argument("--context-window", type=int, default=200000)
    p.add_argument("--max-tokens", type=int, default=8192)
    p.add_argument("--replace", action="store_true")
    p.add_argument("--dry-run", action="store_true")

    p = sub.add_parser("cleanup-sessions", help="重置目标 agent 的旧会话")
    p.add_argument("--agent", required=True)
    p.add_argument("--scope", choices=["main", "all"], default="main")
    p.add_argument("--dry-run", action="store_true")

    p = sub.add_parser("onboard", help="自动测试并接入 provider/model，再绑定 agent 或加入 fallback")
    p.add_argument("--provider", required=True)
    p.add_argument("--base-url", required=True)
    p.add_argument("--api-key")
    p.add_argument("--api-key-env")
    p.add_argument("--model-name", required=True, help="你拿到的模型名或近似名")
    p.add_argument("--model-label", help="注册到配置里的展示名；默认沿用探测到的 model id")
    p.add_argument("--api", choices=["openai-completions", "openai-responses", "anthropic-messages"])
    p.add_argument("--auth")
    p.add_argument("--auth-header", choices=["true", "false"])
    p.add_argument("--header", action="append", default=[])
    p.add_argument("--reasoning", choices=["true", "false"], default="false")
    p.add_argument("--input", default="text,image")
    p.add_argument("--context-window", type=int, default=200000)
    p.add_argument("--max-tokens", type=int, default=8192)
    p.add_argument("--bind-agent")
    p.add_argument("--add-fallback", choices=["agent", "default"])
    p.add_argument("--cleanup-sessions", choices=["main", "all"], default="main")
    p.add_argument("--replace-provider", action="store_true")
    p.add_argument("--replace-model", action="store_true")
    p.add_argument("--restart", action="store_true")
    p.add_argument("--dry-run", action="store_true")

    p = sub.add_parser("validate", help="验证当前配置")
    p.add_argument("--restart", action="store_true")

    return parser


def maybe_cleanup(paths: Paths, agent_id: str | None, scope: str | None, dry_run: bool) -> None:
    if not agent_id or not scope:
        return
    actions = reset_agent_sessions(paths, agent_id, scope=scope, dry_run=dry_run)
    print("== Session Cleanup ==")
    for item in actions:
        print(f"- {item}")


def main() -> int:
    parser = build_parser()
    args = parser.parse_args()
    paths = detect_paths()

    if args.command == "validate":
        validate_config()
        print(f"✅ Config valid: {paths.config_path}")
        if args.restart:
            restart_gateway()
            print("✅ Gateway 已重启")
        return 0

    if args.command == "cleanup-sessions":
        actions = reset_agent_sessions(paths, args.agent, scope=args.scope, dry_run=args.dry_run)
        for item in actions:
            print(item)
        return 0

    config = load_json(paths.config_path)
    if args.command == "summary":
        summary(config)
        return 0

    new_config = copy.deepcopy(config)

    if args.command == "set-default":
        set_default_model(new_config, args.model)
        apply_write(paths, new_config, args.dry_run, args.restart)
        return 0

    if args.command == "set-agent":
        set_agent_model(new_config, args.agent, args.model)
        apply_write(paths, new_config, args.dry_run, args.restart)
        maybe_cleanup(paths, args.agent, args.cleanup_sessions, args.dry_run)
        return 0

    if args.command == "set-fallbacks":
        set_fallbacks(new_config, args.scope, split_models(args.models), args.agent)
        apply_write(paths, new_config, args.dry_run, args.restart)
        maybe_cleanup(paths, args.agent if args.scope == "agent" else None, args.cleanup_sessions, args.dry_run)
        return 0

    if args.command == "add-alias":
        add_alias(new_config, args.model, args.alias)
        apply_write(paths, new_config, args.dry_run, restart=False)
        return 0

    if args.command == "add-provider":
        ensure_provider(
            new_config,
            provider_name=args.provider,
            base_url=normalize_base_url(args.base_url),
            api=args.api,
            api_key=resolve_api_key(args),
            auth=args.auth,
            auth_header=coerce_bool(args.auth_header) if args.auth_header is not None else None,
            headers=parse_headers(args.header),
            replace=args.replace,
        )
        apply_write(paths, new_config, args.dry_run, restart=False)
        return 0

    if args.command == "add-model":
        add_model_to_provider(
            new_config,
            provider_name=args.provider,
            model_id=args.model_id,
            name=args.name,
            api=args.api,
            reasoning=coerce_bool(args.reasoning),
            inputs=split_models(args.input),
            context_window=args.context_window,
            max_tokens=args.max_tokens,
            replace=args.replace,
        )
        apply_write(paths, new_config, args.dry_run, restart=False)
        return 0

    if args.command == "onboard":
        if args.add_fallback == "agent" and not args.bind_agent:
            raise ValueError("--add-fallback agent 时必须同时提供 --bind-agent")
        updated_config, probe, actions = onboard_model(paths, config, args)
        print("== Onboard Plan ==")
        for item in actions:
            print(f"- {item}")
        print(f"- 可选模型列表数: {len(probe.available_models)}")
        apply_write(paths, updated_config, args.dry_run, restart=args.restart)
        maybe_cleanup(paths, args.bind_agent, args.cleanup_sessions if args.bind_agent else None, args.dry_run)
        return 0

    parser.error(f"未处理命令: {args.command}")
    return 1


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except Exception as exc:
        print(f"❌ {exc}", file=sys.stderr)
        raise SystemExit(1)
