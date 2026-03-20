---
name: openclaw-model-governor
description: 管理 OpenClaw 的模型治理：查看默认模型与各代理模型分配、切换主模型、调整 fallback、维护模型 alias、给已有 provider 增加模型、接入新的 provider。适用于用户要求“切换模型”“给某个代理换模型”“统一管理代理使用模型”“新增模型”“新增 provider / API 源”“整理模型 alias / fallback”，或要求“只给 key + 地址 + 模型名，自动测试后接入并绑定到 agent / fallback”时。
---

# OpenClaw Model Governor

用这个技能做 **模型治理**，不是只改一个字段。

目标分 4 类：
1. **看现状**：默认模型、各代理主模型、fallback、provider、alias
2. **做切换**：给默认或单个代理换主模型 / fallback
3. **做扩容**：新增 alias、往已有 provider 增加模型、接入新 provider
4. **做接入闭环**：只给 key / base_url / model_name，自动探测协议、curl 测试、注册 provider+model，并可绑定 agent / 加入 fallback / 清理旧会话
5. **做运行治理**：把跨代理可复用的运行问题、排障经验、稳定性规则沉淀到共享规则层，并同步写回管理技能

## 快速入口

先跑概览，别盲改：

```bash
python3 skills/openclaw-model-governor/scripts/model_governor.py summary
```

### 常见动作

**给单个代理换主模型，并清理旧会话**
```bash
python3 skills/openclaw-model-governor/scripts/model_governor.py set-agent \
  --agent general-agent \
  --model ai98/gemini-3-flash-preview \
  --cleanup-sessions main
```

**重设 fallback，并清理旧会话**
```bash
python3 skills/openclaw-model-governor/scripts/model_governor.py set-fallbacks \
  --scope agent \
  --agent general-agent \
  --models zhongzhuan-liang/claude-sonnet-4-6,zhongzhuan-liang/claude-opus-4-6 \
  --cleanup-sessions main
```

**只给 key + 地址 + 模型名，自动接入并挂到 agent**
```bash
export DEMO_API_KEY='xxx'
python3 skills/openclaw-model-governor/scripts/model_governor.py onboard \
  --provider demo \
  --base-url https://example.com/v1 \
  --api-key-env DEMO_API_KEY \
  --model-name my-model \
  --bind-agent writer-agent \
  --add-fallback agent \
  --cleanup-sessions main \
  --restart
```

## 工作流决策

### A. 只是切换现有模型
直接用脚本：
- `set-default`
- `set-agent`
- `set-fallbacks`

这是低风险路径。脚本会：
- 自动备份配置
- 写入后自动 `openclaw config validate`
- 校验失败自动回滚
- 可选清理目标 agent 的旧会话 transcript

### B. 想新增模型，但 provider 已存在
先读 `references/config-patterns.md`，然后用：
- `add-model`

适用于：
- 同一个 API 源新上了新模型
- 只需要把模型注册进当前 provider 的 `models[]`

### C. 想新增一个新的 API 源 / provider
先读 `references/config-patterns.md`，再用：
- `add-provider`
- `add-model`

注意：新增 provider 只是把配置接进来，**不等于调用一定可用**。加完之后还要继续验：

```bash
openclaw models status --probe --plain
```

### D. 想一键接入并挂到 agent / fallback
直接用：
- `onboard`

`onboard` 会依次做：
1. `/models` + 最小请求探针（本质是自动 curl 测试）
2. 按你给的 `model-name` 做匹配
3. 注册 provider
4. 注册 model
5. 可选绑定到 `--bind-agent`
6. 可选加入 `--add-fallback agent|default`
7. 可选重启 gateway
8. 可选清理目标 agent 的旧会话 transcript

### E. 想把“本次踩坑经验”升级成 6 代理共享规则
优先同时改两处：
1. 共享规则：`/root/.openclaw/shared-memory/agent-runtime-rules-v2.md`
2. 管理技能：当前技能 `SKILL.md`

适用场景：
- 这次踩坑不只是单个代理私有问题
- 会影响多个代理的稳定性 / 交互体验 / 运维判断
- 需要后续统一执行，而不是靠当前会话记住

推荐写法：
- 先写“故障信号”
- 再写“排查顺序”
- 再写“默认动作”
- 最后写“体验层硬规则”（例如先占位再深查）

## 必守规则

- 写操作优先走 `scripts/model_governor.py`，不要手抖直接乱改 JSON
- 改配置前先看 summary
- 新 provider / 新模型接入后，`validate` 通过只是第一层；还要 probe，最后还要真实跑一次代理任务
- 如果只是想给模型起易记名字，优先加 alias，不要乱改 model id
- 如果只是担心稳定性，优先调 fallback，不要一上来换掉主模型
- 涉及代理主模型切换时，建议同时加 `--cleanup-sessions main`，避免旧 transcript 把旧模型上下文继续带进来

## 资源

### scripts/
- `scripts/model_governor.py`：模型治理主脚本。支持概览、切换、fallback、alias、provider、model 写入、onboard 自动接入、session cleanup。

### references/
- `references/config-patterns.md`：新增 provider / model 时再读。里面有配置形状、风险边界和推荐验收顺序。

## 本次新增治理经验（6代理共享）

### 1. 先占位，再深查
- 任何预计超过 3 秒的动作，先给用户一条占位回复，再做日志排查、全盘扫描、网络探测或批量读取。
- 否则即便系统还在工作，用户体感也会变成“断线”。

### 2. `session file locked` 优先按运行时锁竞争处理
- 当日志出现 `session file locked (timeout 10000ms)` 时，优先怀疑 gateway / agent 的 session 锁竞争。
- 不要第一时间把锅甩给模型慢、provider 差或网络抖动。

### 3. 多模型一起失败，不代表多模型同时坏了
- 若同时看到 `lane task error` + `All models failed (3)` + `.jsonl.lock`，更可能是共享的 session / 调度层故障，而不是 3 个模型同时不可用。

### 4. 排查要降噪
- 优先查精确日志和锁文件，不要一上来 `grep -R /root/.openclaw` 全盘硬扫。
- 全盘扫描会把备份、历史产物、无关目录全部卷进来，拖慢排查本身。

## 已知陷阱（必读）

### ⚠️ `--restart` 在无 systemd 环境下不等于真正重启网关

**现象**：`set-agent` / `onboard` 带 `--restart` 执行后，脚本报告"配置写入成功"，但新开的代理会话 transcript 里 `model-snapshot` 仍显示旧 provider / 旧模型。

**根因**：本机运行在容器或无 systemd 环境时，`openclaw gateway restart` 实际无法通过 systemd 重启进程，日志会出现：
```
Gateway service disabled.
systemd user services are unavailable
```
此时网关进程仍是旧的，配置虽已写入磁盘，但运行态没有重新加载。

**正确处理流程**：
1. 执行 `set-agent` / `onboard`（不带 `--restart` 也可以，配置已写入）
2. 手动前台重启网关：
   ```bash
   openclaw gateway run --force
   ```
   （后台 exec 启动，让旧进程被 `--force` 杀掉，新进程接管）
3. 等网关重新监听后，触发代理新会话（发一条消息或 `/new`）
4. 读新 transcript 里的 `model-snapshot`，确认 `provider` 字段已切换

**验收命令**：
```bash
python3 - <<'PY'
import json, pathlib, glob
sessions_dir = pathlib.Path('/root/.openclaw/agents/<agent-id>/sessions')
files = sorted([f for f in sessions_dir.glob('*.jsonl')], key=lambda f: f.stat().st_mtime, reverse=True)
for line in files[0].read_text(errors='ignore').splitlines():
    try:
        obj = json.loads(line)
    except:
        continue
    if obj.get('customType') == 'model-snapshot':
        print('model-snapshot:', obj.get('data', {}))
PY
```
看到 `provider` 字段等于目标 provider 名才算真正切换成功。
