#!/usr/bin/env python3
"""
OpenClaw Model Governor — 模型治理主脚本
支持：列表查看、新增模型、一键切换、安全重启、连通性验证、能力总结

基于 OpenClaw 官方文档 schema 设计：
https://github.com/openclaw/openclaw/blob/main/docs/gateway/configuration-reference.md
"""

import json
import sys
import argparse
import shutil
import subprocess
import urllib.request
import urllib.error
from datetime import datetime
from pathlib import Path

CONFIG_PATH = Path.home() / ".openclaw" / "openclaw.json"
BACKUP_DIR  = Path.home() / ".openclaw" / "backups"

# ─── OpenClaw 官方 Schema 定义 ───────────────────────────────────────────────

# Provider api 类型（官方支持）
API_TYPES = {
    'openai-completions',   # OpenAI 兼容 /chat/completions
    'openai-responses',     # OpenAI Responses API
    'anthropic-messages',    # Anthropic Messages API
    'google-generative-ai',  # Google Gemini
    'bedrock-converse-stream', # AWS Bedrock Converse
}

# Provider 最小必需字段
PROVIDER_REQUIRED_FIELDS = {'baseUrl', 'api'}

# Model Entry 最小必需字段
MODEL_REQUIRED_FIELDS = {'id'}

# 模型类型 → API 类型 自动推断表（从实际配置反推）
MODEL_TYPE_MAP = {
    'claude-':    {'api': 'anthropic-messages'},
    'gpt-':       {'api': 'openai-completions'},
    'gemini':     {'api': 'openai-completions'},
    'glm-':       {'api': 'openai-completions'},
    'grok-4':     {'api': 'openai-completions'},
    'grok-3':     {'api': 'openai-completions'},
    'deepseek':   {'api': 'openai-completions'},
    'zhipu':      {'api': 'openai-completions'},
    'moonshot':   {'api': 'openai-completions'},
    'kimi-':      {'api': 'openai-completions'},
    'qwen-':      {'api': 'openai-completions'},
    'yi-':        {'api': 'openai-completions'},
    'llama-':     {'api': 'openai-completions'},
    'mistral-':   {'api': 'openai-completions'},
    'minimax':    {'api': 'anthropic-messages'},
    'zai-org':    {'api': 'openai-completions'},
}

# 模型 ID 前缀 → 推理模型标记（从实际配置提取）
REASONING_MODELS = {
    'claude-opus-4-6': True,
    'claude-sonnet-4': False,
    'gpt-5.4':         True,
    'gpt-5.3-codex':   True,
    'gpt-5.2':         False,
    'gpt-5.4-mini':    True,
    'MiniMax':         True,
    'gemini-3-pro-preview-thinking': True,
    'gemini-3.1-pro':  False,
    'gemini-3-flash':  False,
    'grok-4.20-0309-reasoning':    True,
    'grok-4.20-0309-non-reasoning': False,
    'grok-4-1-fast':  False,
    'glm-5-t':        True,
    'deepseek':       False,
    'zai-org':        False,
}

# 典型 contextWindow 参考值（从实际配置提取）
CONTEXT_WINDOW_DEFAULTS = {
    'claude-opus-4-6':  1000000,
    'claude-sonnet-4':  1000000,
    'gpt-5.4':          1025000,  # Codex 可到 1025k
    'gpt-5.3-codex':    200000,
    'gpt-5.4-mini':      391000,
    'gpt-5.2':           200000,
    'MiniMax':           204800,
    'gemini-3.1-pro':   1000000,
    'gemini-3-flash':   1048576,
    'gemini-3.1-flash-lite': 1048576,
    'grok-4.20':        1953000,
    'grok-4.1':         131072,
    'glm-5-t':          200000,
    'deepseek':         200000,
    'zai-org':          200000,
}

# 典型 maxTokens 参考值
MAXTOKENS_DEFAULTS = {
    'claude-':    128000,
    'gpt-':       8192,
    'gemini':     8192,
    'grok':       8192,
    'glm':        8192,
    'deepseek':   8192,
    'minimax':    131072,
}

# 已注册 Provider baseUrl 速查表
PROVIDER_BASEURLS = {
    'sixmq':            'https://api.aicy.pro/v1',
    'sixmq-glm':        'https://api.aicy.pro/v1',
    'sub2api':          'https://vpsairobot.com/v1',
    'xiaoro':           'https://xiaoro.12260808.vip/v1',
    'codexapis':        'https://www.codexapis.com:443/v1',
    'codexapis-claude':'https://www.codexapis.com:443/v1',
    'ccvibe':           'http://150.109.59.10:8080',
    'ai98':             'https://ai98.vip/v1',
    'lemonapi':         'https://new.lemonapi.site/v1',
    'yunyi-claude':     'https://yunyi.rdzhvip.com/claude',
    'minimax':          'https://api.ttxxvv.cn',
    'default':          'https://api.siliconflow.cn/v1',
    'zhizengzeng':      'https://api.zhizengzeng.com/v1',
    'smallai':          'https://grok.keungliang.dpdns.org/v1',
}

# ─── 工具函数 ────────────────────────────────────────────────────────────────

def run_cmd(cmd, timeout=15):
    try:
        r = subprocess.run(cmd, shell=True, capture_output=True, text=True, timeout=timeout)
        return r.stdout.strip(), r.stderr.strip(), r.returncode
    except subprocess.TimeoutExpired:
        return "", "timeout", -1

def backup_config(prefix="model-governor"):
    BACKUP_DIR.mkdir(exist_ok=True)
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    path = BACKUP_DIR / f"{prefix}-{ts}.json"
    shutil.copy2(CONFIG_PATH, path)
    print(f"  💾 备份: {path.name}")
    return path

def load_config():
    try:
        with open(CONFIG_PATH) as f:
            return json.load(f)
    except json.JSONDecodeError as e:
        print(f"❌ openclaw.json 解析失败: {e}")
        sys.exit(1)

def save_config(cfg):
    try:
        with open(CONFIG_PATH, 'w') as f:
            json.dump(cfg, f, indent=2, ensure_ascii=False)
    except OSError as e:
        print(f"❌ 保存 openclaw.json 失败: {e}")
        sys.exit(1)

def auto_detect_api_type(model_id: str) -> str:
    for prefix, info in MODEL_TYPE_MAP.items():
        if model_id.lower().startswith(prefix.lower()):
            return info['api']
    return 'openai-completions'  # 安全默认值

def get_gateway_reload_mode(cfg) -> str:
    """获取当前 gateway reload 模式"""
    return cfg.get('gateway', {}).get('reload', {}).get('mode', 'hybrid')

def get_config_hash(cfg) -> str:
    """获取配置 hash（用于 config.apply）"""
    return cfg.get('meta', {}).get('hash', '') or cfg.get('_hash', '') or ''

# ─── Schema 校验 ─────────────────────────────────────────────────────────────

def validate_provider(p: dict, provider_id: str) -> tuple[bool, str]:
    """校验 Provider 配置合法性，返回 (是否合法, 错误信息)"""
    missing = PROVIDER_REQUIRED_FIELDS - set(p.keys())
    if missing:
        return False, f"[{provider_id}] 缺少必需字段: {missing}"
    if p.get('api') not in API_TYPES:
        return False, (
            f"[{provider_id}] api 类型 '{p.get('api')}' 不在官方支持列表中: "
            f"{API_TYPES}"
        )
    return True, ""

def validate_model_entry(m: dict, provider_id: str) -> tuple[bool, str]:
    """校验 Model Entry 合法性"""
    missing = MODEL_REQUIRED_FIELDS - set(m.keys())
    if missing:
        return False, f"[{provider_id}] 模型条目缺少必需字段: {missing}"
    return True, ""

# ─── 1. 列表总览 ─────────────────────────────────────────────────────────────

def cmd_list(args):
    cfg = load_config()
    providers = cfg.get('models', {}).get('providers', {})
    agents    = cfg.get('agents', {}).get('list', [])
    defaults  = cfg.get('agents', {}).get('defaults', {}).get('model', {})
    reload_mode = get_gateway_reload_mode(cfg)

    print(f"\n{'═'*62}")
    print(f"  🏛  PROVIDERS & MODELS   (gateway reload: {reload_mode})")
    print(f"{'═'*62}")
    for pid, p in providers.items():
        models = p.get('models', [])
        api = p.get('api', '')
        base = p.get('baseUrl', '')
        valid, _ = validate_provider(p, pid)
        icon = "✅" if valid else "⚠️ "
        print(f"\n  {icon} [{pid}]  {base}  [{api}]")
        for m in models:
            mid   = m.get('id', '')
            mname = m.get('name', mid)
            m_valid, _ = validate_model_entry(m, pid)
            m_icon = "✅" if m_valid else "⚠️ "
            extras = []
            if m.get('reasoning'):
                extras.append("🧠")
            if m.get('contextWindow'):
                extras.append(f"ctx:{m['contextWindow']//1000}k")
            extra_str = "  " + " ".join(extras) if extras else ""
            print(f"      {m_icon} {mid}  ({mname}){extra_str}")

    print(f"\n{'═'*62}")
    print(f"  🤖  AGENTS MODEL CONFIG")
    print(f"{'═'*62}")
    for a in agents:
        aid    = a.get('id', '')
        m      = a.get('model', {})
        primary = m.get('primary', '-') if isinstance(m, dict) else str(m)
        fbs    = m.get('fallbacks', []) if isinstance(m, dict) else []
        print(f"\n  [{aid}]")
        print(f"    primary   : {primary}")
        for i, fb in enumerate(fbs, 1):
            print(f"    fallback{i}: {fb}")

    print(f"\n{'═'*62}")
    print(f"  📌  DEFAULTS")
    print(f"{'═'*62}")
    print(f"  primary   : {defaults.get('primary','-')}")
    for i, fb in enumerate(defaults.get('fallbacks', []), 1):
        print(f"  fallback{i}: {fb}")
    print()
    return None

# ─── 2. 新增模型 ─────────────────────────────────────────────────────────────

def _auto_reasoning(model_id: str) -> bool:
    """从已知配置反推是否为推理模型"""
    for prefix, val in REASONING_MODELS.items():
        if prefix in model_id:
            return val
    return False

def _auto_context_window(model_id: str) -> int:
    """从已知配置反推 contextWindow，无匹配则返回保守默认值"""
    for prefix, val in CONTEXT_WINDOW_DEFAULTS.items():
        if prefix in model_id:
            return val
    # 保守默认值（无配置参照时）
    return 200000

def _auto_max_tokens(model_id: str, api_type: str) -> int:
    """从已知配置反推 maxTokens"""
    for prefix, val in MAXTOKENS_DEFAULTS.items():
        if prefix.lower() in model_id.lower():
            return val
    # 保守默认值
    if api_type == 'anthropic-messages':
        return 128000
    return 8192

def cmd_add_model(args):
    cfg = load_config()
    providers = cfg.setdefault('models', {}).setdefault('providers', {})

    model_id    = args.model_id
    provider_id = args.provider
    model_name  = args.name or model_id

    # 推断 API 类型
    api_type = auto_detect_api_type(model_id)
    print(f"[识别] {model_id} → API类型: {api_type}")

    # Provider 处理
    if provider_id in providers:
        p = providers[provider_id]
        valid, err = validate_provider(p, provider_id)
        if not valid:
            print(f"⚠️  已有 Provider [{provider_id}] 校验失败: {err}")
            proceed = input("  仍要继续追加模型？（输入 yes 强制继续）: ")
            if proceed.strip() != 'yes':
                print("已取消。")
                return None
        print(f"[已有] {provider_id} | baseUrl={p.get('baseUrl','')} | api={p.get('api','')}")

        # 检查模型是否重复
        existing = [m for m in p.get('models', []) if m.get('id') == model_id]
        if existing:
            print(f"⚠️  模型 {model_id} 已在 [{provider_id}] 中，跳过。")
            return None
    else:
        # 新建 Provider
        base_url = PROVIDER_BASEURLS.get(provider_id)
        if not base_url:
            base_url = input(
                f"[新建] Provider [{provider_id}] 未登记 baseUrl，请输入完整 baseUrl（含 /v1）: "
            ).strip()
            if not base_url:
                print("已取消。")
                return None
        p = {
            'baseUrl': base_url,
            'api':     api_type,
            'models':  []
        }
        providers[provider_id] = p
        print(f"[新建] Provider [{provider_id}] | baseUrl={base_url} | api={api_type}")

    # 构建模型条目（按官方 schema 完整参数）
    # 自动推断 reasoning / contextWindow / maxTokens（基于已知配置）
    reasoning = _auto_reasoning(model_id)
    ctx_win   = _auto_context_window(model_id)
    max_tok   = _auto_max_tokens(model_id, api_type)

    new_model_entry = {
        'id':            model_id,
        'name':          model_name,
        'api':           api_type,          # 部分 provider 要求 model 层也声明
        'reasoning':     reasoning,
        'input':         ['text', 'image'], # 大多数模型支持 text+image
        'cost':          {'input': 0, 'output': 0, 'cacheRead': 0, 'cacheWrite': 0},
        'contextWindow': ctx_win,
        'maxTokens':     max_tok,
    }

    # 用户显式传参优先覆盖自动推断值
    if hasattr(args, 'reasoning') and args.reasoning:
        new_model_entry['reasoning'] = True
    if hasattr(args, 'context_window') and args.context_window:
        new_model_entry['contextWindow'] = int(args.context_window)
    if hasattr(args, 'max_tokens') and args.max_tokens:
        new_model_entry['maxTokens'] = int(args.max_tokens)
    if hasattr(args, 'input_types') and args.input_types:
        new_model_entry['input'] = args.input_types.split(',')
    if hasattr(args, 'text_only') and args.text_only:
        new_model_entry['input'] = ['text']

    print(f"[推断] reasoning={reasoning} ctx={ctx_win//1000}k maxTokens={max_tok}")
    print(f"[推断] input={new_model_entry['input']}")

    providers[provider_id].setdefault('models', []).append(new_model_entry)
    print(f"[新增] {provider_id}/{model_id}  ({model_name})")

    # Schema 校验
    all_valid = True
    for m in providers[provider_id]['models']:
        v, err = validate_model_entry(m, provider_id)
        if not v:
            print(f"  ⚠️  模型 {m.get('id','?')} 校验: {err}")
            all_valid = False
    if not all_valid:
        proceed = input("  存在校验警告，是否强制保存？（输入 yes 强制保存）: ")
        if proceed.strip() != 'yes':
            print("已取消写入。")
            return None

    # Dry-run：仅预览，不写盘
    if getattr(args, 'dry_run', False):
        print(f"\n  [PREVIEW] 将写入 {provider_id}/{model_id} 的 Model Entry：")
        print(json.dumps(new_model_entry, indent=2, ensure_ascii=False))
        print("\n  （dry-run，未写入。去掉 --dry-run 才会实际保存）")
        return None

    # 备份 + 写盘
    bp = backup_config(f"add-model-{model_id.replace('/','-')}")
    save_config(cfg)
    print(f"[保存] openclaw.json 已更新 ({bp.name})")

    # 后置验证
    if args.verify:
        print(f"\n[验证] 探测 {provider_id}/{model_id} 连通性...")
        ok, msg = probe_model(provider_id, model_id)
        status = "✅" if ok else "❌"
        print(f"  {status} {msg}")

    # 重启
    if args.restart:
        restart_info = safe_restart(args)
        if restart_info:
            print(f"  ✅ 网关已重启")

    print(f"\n✅ 模型 {model_id} 已注册到 [{provider_id}]")
    return None

# ─── 2b. 删除模型 ────────────────────────────────────────────────────────────

def cmd_delete_model(args):
    cfg  = load_config()
    providers = cfg.get('models', {}).get('providers', {})
    provider_id = args.provider
    model_id   = args.model_id

    if provider_id not in providers:
        print(f"❌ Provider [{provider_id}] 不存在")
        return None

    p = providers[provider_id]
    models = p.get('models', [])
    before = len(models)
    remaining = [m for m in models if m.get('id') != model_id]

    if len(remaining) == before:
        print(f"❌ 模型 {model_id} 不在 [{provider_id}] 中")
        return None

    deleted = [m for m in models if m.get('id') == model_id]
    print(f"[找到] {provider_id}/{model_id} ({deleted[0].get('name','')})")

    # Dry-run
    if getattr(args, 'dry_run', False):
        print(f"\n  [PREVIEW] 删除后将剩余 {len(remaining)} 个模型：")
        for m in remaining:
            print(f"    - {m.get('id')} ({m.get('name','')})")
        print(f"\n  （dry-run，未删除。去掉 --dry-run 才会实际删除）")
        return None

    # 危险操作二次确认
    if not args.force:
        confirm = input(f"  ⚠️  确认删除 {provider_id}/{model_id}？（输入模型ID确认）: ")
        if confirm.strip() != model_id:
            print("已取消。")
            return None

    # 备份 + 写盘
    bp = backup_config(f"del-model-{model_id.replace('/','-')}")
    p['models'] = remaining
    save_config(cfg)
    print(f"[保存] {bp.name}，已删除 {model_id}")
    print(f"\n✅ 已从 [{provider_id}] 删除模型 {model_id}（剩余 {len(remaining)} 个）")
    return None

# ─── 3. 切换模型 ─────────────────────────────────────────────────────────────

def cmd_switch(args):
    cfg         = load_config()
    agents_cfg  = cfg.get('agents', {})
    agent_list  = agents_cfg.get('list', [])
    new_model   = args.model
    target      = args.agent
    scope       = args.scope

    # 解析 scope
    if target == 'all':
        scope = 'all'
    elif scope is None:
        scope = 'specific'

    bp = backup_config(f"switch-{new_model.replace('/','-')}")
    print(f"[备份] {bp.name}")

    updated = []
    old_models = []
    if scope == 'all' or target == 'all':
        for a in agent_list:
            old_models.append((a.get('id'), a.get('model', {}).get('primary', '-')))
            a['model'] = {'primary': new_model}
            updated.append(a.get('id', '?'))
        agents_cfg.get('defaults', {})['model'] = {'primary': new_model, 'fallbacks': []}
        print(f"[切换] 全部 {len(updated)} 个 Agent → {new_model}")
    else:
        found = False
        for a in agent_list:
            if a.get('id') == target:
                old_models.append((target, a.get('model', {}).get('primary', '-')))
                a['model'] = {'primary': new_model}
                updated.append(target)
                found = True
                print(f"[切换] [{target}] → {new_model}")
                break
        if not found:
            print(f"❌ Agent [{target}] 不存在")
            return None

    # Dry-run：仅预览，不写盘
    if getattr(args, 'dry_run', False):
        print(f"\n  📋 切换预览：")
        for oid, omodel in old_models:
            print(f"    [{oid}] {omodel}  →  {new_model}")
        print(f"\n  （dry-run，未写入。去掉 --dry-run 才会实际保存）")
        return None

    save_config(cfg)
    print(f"[保存] openclaw.json 已更新")

    if args.verify:
        pid, mid = new_model.split('/', 1) if '/' in new_model else ('unknown', new_model)
        ok, msg = probe_model(pid, mid)
        print(f"  {'✅' if ok else '❌'} {msg}")

    if args.restart:
        safe_restart(args)

    print(f"\n✅ 已切换 {len(updated)} 个 Agent → {new_model}")
    return None

# ─── 4. 安全重启 ─────────────────────────────────────────────────────────────

def safe_restart(args=None, force=False) -> bool:
    """
    安全重启网关。

    策略（按 gateway reload mode）：
      - hot：直接热重载（不重启进程）
      - hybrid（默认）：尝试热重载，失败则自动重启
      - restart / off：走 config.apply RPC 完整重启

    前置检查：
      1. 检查 trigger.timer 状态
      2. 检查 cron 任务状态
      3. 检查磁盘空间
      4. 禁止凌晨 03:00-04:00 重启
    """
    cfg = load_config()
    reload_mode = get_gateway_reload_mode(cfg)

    # 时间检查（强制不检查 --force）
    if not force:
        now = datetime.now()
        if now.hour == 3:
            print("⚠️  凌晨 03:00-04:00 为网关高风险时段，拒绝自动重启。")
            print("   如需强制重启，请加 --force")
            return False

    print(f"[重启] gateway reload mode = {reload_mode}")

    # 前置检查
    if not force:
        print("[检] trigger.timer ...")
        out, err, code = run_cmd("systemctl is-active openclaw-trigger.timer")
        if code == 0:
            print(f"    trigger.timer: active ✅")
        else:
            print(f"    trigger.timer: inactive ⚠️  (code={code})")

        print("[检] cron jobs ...")
        out2, _, _ = run_cmd("openclaw cron list --json 2>/dev/null || echo '[]'")
        try:
            jobs = json.loads(out2)
            print(f"    cron jobs: {len(jobs)} 个")
        except Exception:
            print(f"    cron list 读取失败（可忽略）")

        print("[检] 磁盘空间 ...")
        out3, _, _ = run_cmd("df -h / | tail -1 | awk '{print $5}'")
        pct = out3.replace('%', '').strip()
        if pct and int(pct) > 85:
            print(f"    磁盘 {pct}% ⚠️  超过 85%，建议先清理再重启")
        else:
            print(f"    磁盘 {pct}% ✅")

    # 执行重启
    print("[重启] openclaw gateway restart ...")
    if reload_mode in ('hot', 'hybrid'):
        # 热重载走 RPC
        base_hash = get_config_hash(cfg)
        # 先尝试热重载
        out, err, code = run_cmd(
            f"openclaw gateway call config.patch --params '{{"
            f'"raw": {json.dumps(cfg).replace(chr(39), chr(34))}'
            f"}}' 2>&1",
            timeout=30
        )
        if code == 0 and 'error' not in out.lower():
            print(f"  ✅ 热重载成功: {out[:80]}")
            return True
        else:
            print(f"  ⚠️  热重载失败或不支持，回退到完整重启")
            # 回退到标准 restart
        run_cmd("openclaw gateway restart 2>&1", timeout=60)
    else:
        run_cmd("openclaw gateway restart 2>&1", timeout=60)

    # 验证上线
    for attempt in range(3):
        out, err, code = run_cmd("openclaw gateway status", timeout=15)
        if code == 0 or 'running' in out.lower() or 'active' in out.lower():
            print(f"  ✅ 网关已上线 [{attempt+1}/3]: {out[:80]}")
            return True
        print(f"  ⏳ 等待网关响应 [{attempt+1}/3]...")
        run_cmd("sleep 5")
    print(f"  ⚠️  网关状态未知，请手动确认: openclaw gateway status")
    return False

def cmd_restart(args):
    safe_restart(args, force=args.force)
    return None

# ─── 5. 连通性验证 ───────────────────────────────────────────────────────────

def probe_model(provider_id: str, model_id: str, timeout: int = 10) -> tuple:
    """探测模型端点连通性"""
    cfg = load_config()
    providers = cfg.get('models', {}).get('providers', {})
    p = providers.get(provider_id)

    if not p:
        return False, f"Provider [{provider_id}] 不存在"
    base_url = p.get('baseUrl', '').rstrip('/')
    api_type = p.get('api', 'openai-completions')

    if not base_url:
        return False, f"[{provider_id}] 无 baseUrl"

    try:
        payload = {
            "model": model_id,
            "max_tokens": 5,
            "messages": [{"role": "user", "content": "hi"}]
        }

        if api_type == 'anthropic-messages':
            url = f"{base_url}/messages"
            data = json.dumps(payload).encode()
            req = urllib.request.Request(url, data=data, headers={
                'Content-Type': 'application/json',
                'x-api-key': 'test-key',
                'anthropic-version': '2023-06-01'
            }, method='POST')
        elif api_type == 'google-generative-ai':
            url = f"{base_url}/generateContent?key=test-key"
            data = json.dumps({"contents": [{"parts": [{"text": "hi"}]}]}).encode()
            req = urllib.request.Request(url, data=data, headers={
                'Content-Type': 'application/json',
            }, method='POST')
        else:
            # openai-completions / openai-responses / bedrock
            url = f"{base_url}/chat/completions"
            data = json.dumps(payload).encode()
            req = urllib.request.Request(url, data=data, headers={
                'Content-Type': 'application/json',
                'Authorization': 'Bearer test-key'
            }, method='POST')

        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return True, f"HTTP {resp.status} — {provider_id}/{model_id} ✅"

    except urllib.error.HTTPError as e:
        code = e.code
        if code in (401, 403, 407):
            return True, f"HTTP {code} 认证问题（端点可达）— {provider_id}/{model_id}"
        if code == 404:
            return False, f"HTTP 404 — 模型 {model_id} 在 [{provider_id}] 不存在"
        if code == 422:
            return False, f"HTTP 422 — 请求格式不被接受"
        if code == 429:
            return True, f"HTTP 429 限速— {provider_id}/{model_id}"
        return False, f"HTTP {code} — {e.reason}"
    except urllib.error.URLError as e:
        return False, f"网络不通 — {e.reason}"
    except Exception as e:
        return False, f"异常 — {str(e)[:80]}"

def cmd_check(args):
    model_input = args.model
    if '/' in model_input:
        pid, mid = model_input.split('/', 1)
        ok, msg = probe_model(pid, mid)
        print(f"{'✅' if ok else '❌'} {msg}")
    else:
        cfg = load_config()
        providers = cfg.get('models', {}).get('providers', {})
        found = False
        for pid, p in providers.items():
            for m in p.get('models', []):
                if model_input in m.get('id', ''):
                    ok, msg = probe_model(pid, m['id'])
                    print(f"{'✅' if ok else '❌'} [{pid}] {m['id']} — {msg}")
                    found = True
        if not found:
            print(f"❌ 未找到模型 '{model_input}'")

# ─── 6. 能力总结 ─────────────────────────────────────────────────────────────

def cmd_summary(args):
    print("""
╔══════════════════════════════════════════════════════════╗
║         OpenClaw 模型治理技能 — 能力总结             ║
╚══════════════════════════════════════════════════════════╝

【MECE 命令体系（互斥且穷尽）】

  list        现状总览（查看，仅读）
  add-model   新增模型（执行，预览确认后写盘）
  switch      切换模型（执行，预览确认后写盘）
  delete-model 删除模型（执行，二次确认后删除）
  restart     安全重启（执行，前置检查后重启）
  check       连通性验证（仅读）
  summary     本总结（仅读）

【设计原则】
  ✅ Preview-first：所有写盘操作均支持 --dry-run 预览
  ✅ 写盘前备份：每次写入前自动备份
  ✅ 凌晨禁区：03:00-04:00 重启需 --force
  ✅ Schema 校验：新增前校验 provider / model entry 合法性
  ✅ dry-run 退出码：预览模式不修改任何文件

【触发词速查】
  "添加 xxx 模型"     → model-governor add-model xxx --provider yyy
  "切换模型"          → model-governor switch --agent zzz --model xxx
  "查看模型配置"      → model-governor list
  "重启网关"          → model-governor restart
  "验证模型连通性"    → model-governor check xxx

【参考文档】
  OpenClaw 配置参考: docs/gateway/configuration-reference.md
  https://github.com/openclaw/openclaw/blob/main/docs/gateway/configuration-reference.md
""")

# ─── 7. validate - 配置校验 ──────────────────────────────────────────────────

def cmd_validate(args):
    """校验配置完整性"""
    print("🔍 配置校验")
    print("=" * 60)
    
    cfg = load_config()
    providers = cfg.get('models', {}).get('providers', {})
    agents = cfg.get('agents', {}).get('list', [])
    defaults = cfg.get('agents', {}).get('defaults', {}).get('model', {})
    
    errors = []
    warnings = []
    
    # 1. 校验 providers
    if args.target in ('all', 'providers'):
        print("\n📦 校验 Providers...")
        for pid, p in providers.items():
            valid, err = validate_provider(p, pid)
            if not valid:
                errors.append(f"Provider [{pid}]: {err}")
                print(f"  ❌ {pid}: {err}")
            else:
                print(f"  ✅ {pid}")
                # 校验 models
                for m in p.get('models', []):
                    m_valid, m_err = validate_model_entry(m, pid)
                    if not m_valid:
                        errors.append(f"Model [{pid}/{m.get('id','?')}]: {m_err}")
                        print(f"      ❌ {m.get('id','?')}: {m_err}")
    
    # 2. 校验 agents 配置
    if args.target in ('all', 'agents'):
        print("\n🤖 校验 Agents...")
        for a in agents:
            aid = a.get('id', '?')
            m = a.get('model', {})
            if isinstance(m, dict):
                primary = m.get('primary', '')
            else:
                primary = str(m)
            
            if not primary:
                warnings.append(f"Agent [{aid}]: 未配置 primary 模型")
                print(f"  ⚠️  {aid}: 未配置 primary 模型")
                continue
            
            # 解析 provider/model
            if '/' in primary:
                provider_id, model_id = primary.split('/', 1)
                if provider_id not in providers:
                    if args.strict:
                        errors.append(f"Agent [{aid}]: provider [{provider_id}] 不存在")
                        print(f"  ❌ {aid}: provider [{provider_id}] 不存在")
                    else:
                        warnings.append(f"Agent [{aid}]: provider [{provider_id}] 不存在")
                        print(f"  ⚠️  {aid}: provider [{provider_id}] 不存在")
                else:
                    # 检查 model 是否在 provider.models[] 中
                    p_models = [m2.get('id') for m2 in providers[provider_id].get('models', [])]
                    if model_id not in p_models:
                        warnings.append(f"Agent [{aid}]: model [{model_id}] 不在 provider [{provider_id}] 的 models 列表中")
                        print(f"  ⚠️  {aid}: model [{model_id}] 不在 provider [{provider_id}] 中")
                    else:
                        print(f"  ✅ {aid}: {primary}")
            else:
                warnings.append(f"Agent [{aid}]: primary 模型 [{primary}] 缺少 provider 前缀")
                print(f"  ⚠️  {aid}: [{primary}] 缺少 provider 前缀")
    
    # 3. 输出总结
    print("\n" + "=" * 60)
    print(f"📊 校验结果:")
    print(f"  ✅ 通过: {len(providers) - len([e for e in errors if 'Provider' in e])}")
    print(f"  ⚠️  警告: {len(warnings)}")
    print(f"  ❌ 错误: {len(errors)}")
    
    if errors:
        print("\n❌ 错误详情:")
        for e in errors:
            print(f"  - {e}")
    
    if warnings:
        print("\n⚠️  警告详情:")
        for w in warnings:
            print(f"  - {w}")
    
    if not errors and not warnings:
        print("\n✅ 配置完整，无错误或警告")
    
    return 0 if not errors else 1

# ─── 8. sync - 会话同步 ──────────────────────────────────────────────────────

    sub.add_parser('list', help='列出所有模型配置').add_argument('--detail', action='store_true')
    p_add = sub.add_parser('add-model', help='新增模型')
    p_add.add_argument('model_id', help='模型 ID（如 gpt-5.4）')
    p_add.add_argument('--provider', '-p', required=True, help='Provider ID')
    p_add.add_argument('--name', '-n', help='显示名称（默认同 model_id）')
    p_add.add_argument('--context-window', help='上下文窗口大小（如 200000）')
    p_add.add_argument('--max-tokens', help='最大输出 tokens（如 8192）')
    p_add.add_argument('--reasoning', action='store_true', help='标记为推理模型')
    p_add.add_argument('--text-only', action='store_true', help='仅文本输入（不加此标志默认为 text+image）')
    p_add.add_argument('--dry-run', action='store_true', help='仅预览（不写盘）')
    p_add.add_argument('--verify', '-v', action='store_true', help='新增后验证连通性')
    p_add.add_argument('--restart', '-r', action='store_true', help='新增后安全重启网关')

    p_sw = sub.add_parser('switch', help='切换 Agent 模型')
    p_sw.add_argument('--agent', '-a', default='all', help='Agent ID（默认 all）')
    p_sw.add_argument('--model', '-m', required=True, help='新模型（provider/model）')
    p_sw.add_argument('--scope', choices=['all', 'defaults', 'specific'], help='切换范围')
    p_sw.add_argument('--dry-run', action='store_true', help='仅预览（不写盘）')
    p_sw.add_argument('--verify', '-v', action='store_true', help='验证连通性')
    p_sw.add_argument('--restart', '-r', action='store_true', help='切换后重启网关')

    p_rs = sub.add_parser('restart', help='安全重启网关')
    p_rs.add_argument('--force', '-f', action='store_true', help='跳过时间窗口检查')

    p_ch = sub.add_parser('check', help='验证模型连通性')
    p_ch.add_argument('model', help='provider/model 或纯 model_id')

    p_del = sub.add_parser('delete-model', help='删除模型')
    p_del.add_argument('model_id', help='模型 ID（如 gpt-5.4）')
    p_del.add_argument('--provider', '-p', required=True, help='Provider ID')
    p_del.add_argument('--dry-run', action='store_true', help='仅预览（不删除）')
    p_del.add_argument('--force', '-f', action='store_true', help='跳过确认直接删除（危险）')

    sub.add_parser('summary', help='输出能力总结')
    p_diag = sub.add_parser('diagnose', help='自动诊断 503 路由错误并输出修复建议')
    p_diag.add_argument('--fix', action='store_true', help='自动执行修复（仅在找到可用路由时）')
    p_diag.add_argument('--log', default='/tmp/openclaw/openclaw-*.log', help='日志文件 glob 路径')
    p_diag.add_argument('--hours', type=float, default=24, help='扫描最近多少小时的日志（默认24）')

    # 新增 4 个治理命令
    p_val = sub.add_parser('validate', help='校验配置完整性')
    p_val.add_argument('--target', choices=['all', 'providers', 'agents', 'aliases'], default='all', help='校验目标')
    p_val.add_argument('--strict', action='store_true', help='严格模式（provider 不存在时报错）')


    args = parser.parse_args()

    if args.cmd == 'list':
        cmd_list(args)
    elif args.cmd == 'add-model':
        cmd_add_model(args)
    elif args.cmd == 'switch':
        cmd_switch(args)
    elif args.cmd == 'restart':
        cmd_restart(args)
    elif args.cmd == 'check':
        cmd_check(args)
    elif args.cmd == 'delete-model':
        cmd_delete_model(args)
    elif args.cmd == 'summary':
        cmd_summary(args)
    elif args.cmd == 'diagnose':
        cmd_diagnose(args)
    elif args.cmd == 'validate':
        cmd_validate(args)
    else:
        parser.print_help()

def main():
    """主入口函数"""
    import argparse
    parser = argparse.ArgumentParser(
        description='OpenClaw 模型治理工具',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog='''
示例:
  python3 model_governor.py list
  python3 model_governor.py add-model --provider sixmq --model gpt-5.4-mini
  python3 model_governor.py switch --agent general-agent --model sixmq/gpt-5.4-mini
  python3 model_governor.py restart
  python3 model_governor.py check sixmq/gpt-5.4-mini
  python3 model_governor.py summary
  python3 model_governor.py diagnose --fix
  python3 model_governor.py validate --strict
        ''')
    
    sub = parser.add_subparsers(dest='cmd', help='子命令')
    
    # list
    p_list = sub.add_parser('list', help='列出所有已注册模型')
    p_list.add_argument('--format', choices=['table', 'json'], default='table', help='输出格式')
    
    # add-model
    p_add = sub.add_parser('add-model', help='新增模型到 openclaw.json')
    p_add.add_argument('--provider', required=True, help='Provider ID')
    p_add.add_argument('--model', required=True, help='模型名称')
    p_add.add_argument('--alias', help='别名（可选）')
    p_add.add_argument('--dry-run', action='store_true', help='预览变更，不实际写入')
    
    # switch
    p_sw = sub.add_parser('switch', help='切换代理默认模型')
    p_sw.add_argument('--agent', required=True, help='代理名称或 all')
    p_sw.add_argument('--model', required=True, help='模型标识（provider/model 或别名）')
    p_sw.add_argument('--dry-run', action='store_true', help='预览变更，不实际写入')
    p_sw.add_argument('--restart', action='store_true', help='切换后自动重启网关')
    p_sw.add_argument('--force', action='store_true', help='跳过连通性检查')
    
    # restart
    sub.add_parser('restart', help='重启 OpenClaw 网关')
    
    # check
    p_chk = sub.add_parser('check', help='验证模型连通性')
    p_chk.add_argument('model', help='模型标识（provider/model 或别名）')
    
    # delete-model
    p_del = sub.add_parser('delete-model', help='删除模型配置')
    p_del.add_argument('--provider', required=True, help='Provider ID')
    p_del.add_argument('--model', required=True, help='模型名称')
    p_del.add_argument('--dry-run', action='store_true', help='预览变更，不实际写入')
    
    # summary
    sub.add_parser('summary', help='输出能力总结')
    
    # diagnose
    p_diag = sub.add_parser('diagnose', help='自动诊断 503 路由错误并输出修复建议')
    p_diag.add_argument('--fix', action='store_true', help='自动执行修复（仅在找到可用路由时）')
    p_diag.add_argument('--log', default='/tmp/openclaw/openclaw-*.log', help='日志文件 glob 路径')
    p_diag.add_argument('--hours', type=float, default=24, help='扫描最近多少小时的日志（默认24）')
    
    # validate
    p_val = sub.add_parser('validate', help='校验配置完整性')
    p_val.add_argument('--target', choices=['all', 'providers', 'agents', 'aliases'], default='all', help='校验目标')
    p_val.add_argument('--strict', action='store_true', help='严格模式（provider 不存在时报错）')
    
    args = parser.parse_args()
    
    if args.cmd == 'list':
        cmd_list(args)
    elif args.cmd == 'add-model':
        cmd_add_model(args)
    elif args.cmd == 'switch':
        cmd_switch(args)
    elif args.cmd == 'restart':
        cmd_restart(args)
    elif args.cmd == 'check':
        cmd_check(args)
    elif args.cmd == 'delete-model':
        cmd_delete_model(args)
    elif args.cmd == 'summary':
        cmd_summary(args)
    elif args.cmd == 'diagnose':
        cmd_diagnose(args)
    elif args.cmd == 'validate':
        cmd_validate(args)
    else:
        parser.print_help()

# ─── 6. 路由诊断 ────────────────────────────────────────────────────────────

def cmd_diagnose(args):
    """自动诊断模型路由问题，输出修复建议"""
    import subprocess, glob, re
    from pathlib import Path
    from datetime import datetime, timezone, timedelta

    print("🔍 模型路由诊断")
    print("=" * 60)

    # 1. 扫描 gateway 日志，提取 503 路由错误
    log_files = sorted(glob.glob("/tmp/openclaw/openclaw-*.log"), key=lambda p: Path(p).stat().st_mtime, reverse=True)
    log_files += sorted(glob.glob("/root/.openclaw/logs/gateway*.log"), key=lambda p: Path(p).stat().st_mtime, reverse=True)
    log_files = list(dict.fromkeys(log_files))  # dedup

    errors = []  # (timestamp, provider, model, group, raw)
    for lf in log_files[:3]:  # 只扫最新3个
        try:
            with open(lf) as f:
                for line in f:
                    if '503' in line and ('No available channel' in line or 'No available' in line):
                        ts_match = re.search(r'\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}', line)
                        ts = ts_match.group() if ts_match else '?'
                        m_match = re.search(r'model\s+([^\s]+)', line)
                        p_match = re.search(r'provider[s]?\s+([^\s,\"]+)', line)
                        g_match = re.search(r'group\s+([^\s,\"]+)', line)
                        model = m_match.group(1) if m_match else '?'
                        provider = p_match.group(1) if p_match else '?'
                        group = g_match.group(1) if g_match else '?'
                        errors.append((ts, provider, model, group, line.strip()[:150]))
        except Exception as e:
            print(f"  ⚠️ 读日志 {lf} 失败: {e}")

    if errors:
        print(f"\n📋 发现 {len(errors)} 条 503 路由错误:")
        seen = set()
        for ts, p, m, g, raw in errors:
            key = (p, m, g)
            if key not in seen:
                seen.add(key)
                print(f"  [{ts}] {p}/{m}")
                print(f"    分发组: {g}")
                print(f"    原因: 503 No available channel — 该组无可用通道")
                print(f"    日志: {raw[:100]}")
    else:
        print("\n⚠️  未在日志中发现 503 路由错误，跳过自动扫描")
        print("    如需手动测试，请用: model-governor check <model>")

    # 2. 加载当前配置
    cfg = load_config()
    providers = cfg.get('models', {}).get('providers', {})

    # 3. 对报错模型在所有 provider 上做探测
    test_targets = set()
    for _, p, m, g, _ in errors:
        test_targets.add((p, m, g))

    if test_targets:
        print(f"\n🧪 对报错模型做全 provider 连通性探测:")
        results = {}  # (provider, model) -> (ok, msg)
        for provider_id, provider_cfg in providers.items():
            base_url = provider_cfg.get('baseUrl', '').rstrip('/')
            if not base_url:
                continue
            for (orig_p, orig_m, group) in test_targets:
                # 构造候选 model_id 列表
                candidates = []
                # 原始模型名
                if orig_m and orig_m not in ('?', 'unknown'):
                    candidates.append(orig_m)
                # provider 自带的模型列表
                for m2 in provider_cfg.get('models', []):
                    mid = m2.get('id', '')
                    if mid not in candidates:
                        candidates.append(mid)
                # 同一分发组的模型（从报错的 group 推断）
                # 常见 gemini 模型
                for gem in ['gemini-3.1-pro', 'gemini-3.0-flash-thinking',
                             'gemini-2.5-flash', 'gemini-2.0-flash']:
                    if gem not in candidates:
                        candidates.append(gem)

                for candidate_m in candidates[:5]:  # 每 provider 最多测5个
                    ok, msg = probe_model(provider_id, candidate_m, timeout=8)
                    key = (provider_id, candidate_m)
                    if key not in results or not results[key][0]:
                        results[key] = (ok, msg)

        print(f"\n📊 探测结果（OK=可用，Fail=不可用）:")
        working = []
        for (p, m), (ok, msg) in sorted(results.items()):
            icon = "✅" if ok else "❌"
            print(f"  {icon} {p}/{m}")
            print(f"     {msg}")
            if ok:
                working.append((p, m, msg))

        # 4. 生成修复建议
        print(f"\n🔧 修复建议:")
        if working:
            print(f"  已找到 {len(working)} 个可用路由方案:")
            for p, m, msg in working:
                print(f"  ✅ {p}/{m} — {msg}")
            print(f"\n  推荐动作（直接执行）:")
            for p, m, _ in working[:2]:
                # 生成切换命令
                print(f"\n    # 切换 {p}/{m}")
                print(f"    model-governor switch --agent all --model {p}/{m}")
        else:
            print("  ❌ 所有 provider 均无法访问该模型")
            print("  可能原因: API 欠费 / 区域限制 / 域名封锁")

        # 5. 分发组根因分析
        print(f"\n🔎 分发组根因分析:")
        print(f"  503 'No available channel under group X' 的含义:")
        print(f"  → aicy.pro 路由层对不同模型走了不同的 distributor 分发组")
        print(f"  → Grok-Nx: gemini-3.1-pro, gemini-3.0-flash-thinking 等")
        print(f"  → V1: grok-4.20-0309-super 等")
        print(f"  → 绕过方式: 换 provider 子账号（如 sixmq-volume）走不同分发通路")
        print(f"\n  已知可用组合:")
        print(f"  ✅ sixmq-volume/gemini-3.1-pro (Grok-Nx → 绕过)")
        print(f"  ✅ sixmq-volume/gemini-3.0-flash-thinking (Grok-Nx → 绕过)")
        print(f"  ❌ sixmq/gemini-3.1-pro (Grok-Nx → 503)")
        print(f"  ❌ sixmq/grok-4.20-0309-super (V1 → 503，待验证sixmq-volume)")

    # 6. 自动化修复执行
    if args.fix and working:
        print(f"\n🚀 执行自动修复...")
        best = working[0]
        p, m, _ = best
        print(f"  切换到: {p}/{m}")
        class FakeArgs:
            cmd = 'switch'
            agent = 'all'
            model = f"{p}/{m}"
            dry_run = False
            restart = True
            force = False
        cmd_switch(FakeArgs())
    elif args.fix:
        print("\n⚠️  未找到可用路由，无法自动修复")

    return None


if __name__ == '__main__':
    main()

