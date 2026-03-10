# Feishu 路由单一真相源收敛 Implementation Plan

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** 将 Feishu 多账号路由收敛为 `bindings[]` 唯一真相源，逐步移除 `accounts.*.agent` 与冗余默认 agent 配置，同时保证现有主账号与各 Bot 路由不断路。

**Architecture:** 先建立显式 `bindings[]`，把现在分散在 `accounts.main.agent` 与 top-level `channels.feishu.agent` 的隐式路由转成可审计、可回归的显式映射；再分两阶段删除 `accounts.*.agent` 和 `channels.feishu.agent`。每删一层都必须做一次回归验证，确保 DM、文档、Bitable 与多账号消息路由都命中预期 agent。

**Tech Stack:** OpenClaw JSON 配置、Feishu channel routing、Python 配置校验脚本、OpenClaw CLI 回归验证

---

### Task 1: 建立现状快照与回滚点

**Files:**
- Modify: `/root/.openclaw/openclaw.json`
- Create: `/root/.openclaw/backups/openclaw.json.pre-feishu-routing-cleanup.<timestamp>.bak`
- Create: `/root/.openclaw/workspace-general-agent/tmp/feishu-routing-baseline.json`

**Step 1: 备份当前配置**

Run:
```bash
cp /root/.openclaw/openclaw.json \
  /root/.openclaw/backups/openclaw.json.pre-feishu-routing-cleanup.$(date +%Y%m%d-%H%M%S).bak
```

Expected: 生成带时间戳的可回滚配置备份。

**Step 2: 导出 Feishu 路由基线**

Run:
```bash
python3 - <<'PY'
import json
src='/root/.openclaw/openclaw.json'
out='/root/.openclaw/workspace-general-agent/tmp/feishu-routing-baseline.json'
with open(src) as f:
    data=json.load(f)
fei=data.get('channels',{}).get('feishu',{})
base={
  'top_agent': fei.get('agent'),
  'top_appId': fei.get('appId'),
  'requireMention': fei.get('requireMention'),
  'dmScope': fei.get('dmScope'),
  'accounts': fei.get('accounts',{}),
  'bindings': fei.get('bindings'),
}
with open(out,'w') as f:
    json.dump(base,f,ensure_ascii=False,indent=2)
print(out)
PY
```

Expected: `tmp/feishu-routing-baseline.json` 存在，供对账使用。

**Step 3: Commit**

```bash
git add docs/plans/2026-03-10-feishu-routing-cleanup.md
git commit -m "docs: add feishu routing cleanup plan"
```

---

### Task 2: 设计并写入 `bindings[]` 显式路由表

**Files:**
- Modify: `/root/.openclaw/openclaw.json`
- Create: `/root/.openclaw/workspace-general-agent/tmp/feishu-routing-candidate.json`

**Step 1: 枚举账号到 agent 的目标映射**

当前已知目标映射：
- `main` → `general-agent`
- `stock-analyst` → `stock-analyst-agent`
- `cognitive-agent` → `cognitive-agent`
- `trend-agent` → `trend-agent`
- `tech-explorer-agent` → `tech-explorer-agent`
- `writer-agent` → `writer-agent`

**Step 2: 生成候选 bindings 草案**

Run:
```bash
python3 - <<'PY'
import json
src='/root/.openclaw/openclaw.json'
out='/root/.openclaw/workspace-general-agent/tmp/feishu-routing-candidate.json'
with open(src) as f:
    data=json.load(f)
fei=data.setdefault('channels',{}).setdefault('feishu',{})
fei['bindings']=[
  {'account':'main','agent':'general-agent'},
  {'account':'stock-analyst','agent':'stock-analyst-agent'},
  {'account':'cognitive-agent','agent':'cognitive-agent'},
  {'account':'trend-agent','agent':'trend-agent'},
  {'account':'tech-explorer-agent','agent':'tech-explorer-agent'},
  {'account':'writer-agent','agent':'writer-agent'},
]
with open(out,'w') as f:
    json.dump(data,f,ensure_ascii=False,indent=2)
print(out)
PY
```

Expected: 生成包含 `bindings[]` 的候选配置，但暂不覆盖线上配置。

**Step 3: 人工核对是否存在一对多/多对一例外**

重点检查：
- 是否有某个 account 需要故意复用 `general-agent`
- 是否有隐藏测试号/遗留账号未纳入 bindings
- 是否存在文档/Bitable 工具必须依赖 top-level app 的历史路径

**Step 4: 将候选配置写回正式配置**

Run:
```bash
python3 - <<'PY'
import json
src='/root/.openclaw/workspace-general-agent/tmp/feishu-routing-candidate.json'
dst='/root/.openclaw/openclaw.json'
with open(src) as f:
    data=json.load(f)
with open(dst,'w') as f:
    json.dump(data,f,ensure_ascii=False,indent=2)
    f.write('\n')
print(dst)
PY
```

Expected: `/root/.openclaw/openclaw.json` 出现 `channels.feishu.bindings`。

**Step 5: Commit**

```bash
git add /root/.openclaw/openclaw.json
git commit -m "feat: add explicit feishu bindings"
```

---

### Task 3: 做“只加 bindings、不删旧层”的第一轮回归

**Files:**
- Modify: `/root/.openclaw/openclaw.json`
- Create: `/root/.openclaw/workspace-general-agent/tmp/feishu-routing-regression-stage1.md`

**Step 1: 重启/刷新网关配置**

Run:
```bash
openclaw gateway restart || openclaw gateway run --force
```

Expected: 网关可用；若 `systemd --user` 不可用，前台拉起方式可作为兜底。

**Step 2: 核对模型/网关健康**

Run:
```bash
openclaw gateway health
openclaw status
```

Expected: 返回 `OK` 或等价健康状态。

**Step 3: 验证主账号工具路由不回退错 app**

Run:
```bash
python3 - <<'PY'
import json
with open('/root/.openclaw/openclaw.json') as f:
    data=json.load(f)
fei=data['channels']['feishu']
print('bindings=', fei.get('bindings'))
print('top_agent=', fei.get('agent'))
print('main_agent=', fei.get('accounts',{}).get('main',{}).get('agent'))
PY
```

Expected: `bindings` 已存在，`top_agent` 和 `main_agent` 仍保留，作为过渡保险丝。

**Step 4: 做业务回归验证**

验证项：
- 主账号 DM 能正常回到 `general-agent`
- Feishu Doc 可正常读写
- Feishu Bitable 可正常读取/改字段
- 非主账号发消息时命中各自目标 agent

**Step 5: 记录结果**

将每项结果写入：
`/root/.openclaw/workspace-general-agent/tmp/feishu-routing-regression-stage1.md`

格式：
```markdown
- main DM: pass/fail
- doc tool: pass/fail
- bitable tool: pass/fail
- stock account routing: pass/fail
- cognitive account routing: pass/fail
...
```

**Step 6: Commit**

```bash
git add /root/.openclaw/workspace-general-agent/tmp/feishu-routing-regression-stage1.md
git commit -m "test: record feishu bindings regression stage1"
```

---

### Task 4: 删除 `accounts.*.agent`

**Files:**
- Modify: `/root/.openclaw/openclaw.json`
- Create: `/root/.openclaw/workspace-general-agent/tmp/feishu-routing-regression-stage2.md`

**Step 1: 先只删 `accounts.main.agent`**

Run:
```bash
python3 - <<'PY'
import json
p='/root/.openclaw/openclaw.json'
with open(p) as f:
    data=json.load(f)
accounts=data['channels']['feishu'].get('accounts',{})
accounts.get('main',{}).pop('agent',None)
with open(p,'w') as f:
    json.dump(data,f,ensure_ascii=False,indent=2)
    f.write('\n')
print('removed accounts.main.agent')
PY
```

Expected: `main` 账号不再自带 agent，完全依赖 `bindings[]`。

**Step 2: 重启并回归主账号路径**

Run:
```bash
openclaw gateway restart || openclaw gateway run --force
```

Expected: 主账号 DM、Doc、Bitable 仍正常。

**Step 3: 若主账号稳定，再批量删除其余 `accounts.*.agent`**

Run:
```bash
python3 - <<'PY'
import json
p='/root/.openclaw/openclaw.json'
with open(p) as f:
    data=json.load(f)
for account, cfg in data['channels']['feishu'].get('accounts',{}).items():
    cfg.pop('agent',None)
with open(p,'w') as f:
    json.dump(data,f,ensure_ascii=False,indent=2)
    f.write('\n')
print('removed all accounts.*.agent')
PY
```

Expected: `accounts.*` 只保留凭证/元数据，不再承担路由职责。

**Step 4: 回归全量账号**

验证项同 Task 3，但需要特别观察：
- 是否有任一 account 静默回退到 top-level `channels.feishu.agent`
- 是否有工具调用仍拿 top-level appId，而不是目标 account 身份

**Step 5: Commit**

```bash
git add /root/.openclaw/openclaw.json /root/.openclaw/workspace-general-agent/tmp/feishu-routing-regression-stage2.md
git commit -m "refactor: remove feishu account-level agent routing"
```

---

### Task 5: 评估 `channels.feishu.agent` 是否还能删除

**Files:**
- Modify: `/root/.openclaw/openclaw.json`
- Create: `/root/.openclaw/workspace-general-agent/tmp/feishu-routing-regression-stage3.md`

**Step 1: 先做静态检查**

检查条件：
- 所有活跃 account 都已有 `bindings[]`
- 无任何逻辑依赖 top-level 默认 agent 作为兜底
- 错绑/漏绑时系统会显式报错，而不是默默落到默认 agent

**Step 2: 删除 `channels.feishu.agent`**

Run:
```bash
python3 - <<'PY'
import json
p='/root/.openclaw/openclaw.json'
with open(p) as f:
    data=json.load(f)
data['channels']['feishu'].pop('agent',None)
with open(p,'w') as f:
    json.dump(data,f,ensure_ascii=False,indent=2)
    f.write('\n')
print('removed channels.feishu.agent')
PY
```

Expected: top-level 默认 agent 被移除。

**Step 3: 立刻做负向测试**

负向验证：
- 人为构造一个未绑定 account（或临时注释一条 binding）
- 预期系统应显式失败/报未命中，而不是偷偷路由到 `general-agent`

**Step 4: 做最终正向回归**

验证项：
- 主账号 DM
- 多账号 DM
- Doc 工具
- Bitable 工具
- 群聊 mention 路由（如果当前已接群）

**Step 5: Commit**

```bash
git add /root/.openclaw/openclaw.json /root/.openclaw/workspace-general-agent/tmp/feishu-routing-regression-stage3.md
git commit -m "refactor: remove top-level feishu default agent"
```

---

### Task 6: 顺手补两项结构治理

**Files:**
- Modify: `/root/.openclaw/openclaw.json`
- Test: `/root/.openclaw/workspace-general-agent/tmp/feishu-routing-governance-check.md`

**Step 1: 设置更稳的 DM 隔离策略**

目标值：
- `channels.feishu.dmScope = "per-account-channel-peer"`

Run:
```bash
python3 - <<'PY'
import json
p='/root/.openclaw/openclaw.json'
with open(p) as f:
    data=json.load(f)
data['channels']['feishu']['dmScope']='per-account-channel-peer'
with open(p,'w') as f:
    json.dump(data,f,ensure_ascii=False,indent=2)
    f.write('\n')
print('dmScope set')
PY
```

Expected: 多 Bot DM 会话按账号隔离，不串线。

**Step 2: 评估群聊是否应启用 `requireMention=true`**

如果已接入群聊，建议开启：
```bash
python3 - <<'PY'
import json
p='/root/.openclaw/openclaw.json'
with open(p) as f:
    data=json.load(f)
data['channels']['feishu']['requireMention']=True
with open(p,'w') as f:
    json.dump(data,f,ensure_ascii=False,indent=2)
    f.write('\n')
print('requireMention enabled')
PY
```

Expected: 群聊噪音显著降低；仅在明确提及时触发代理。

**Step 3: Commit**

```bash
git add /root/.openclaw/openclaw.json
git commit -m "chore: tighten feishu dm and group routing policy"
```

---

### Task 7: 写入操作手册，防止以后再长出第二真相源

**Files:**
- Create: `/root/.openclaw/workspace-general-agent/docs/feishu-routing-source-of-truth.md`
- Modify: `/root/.openclaw/workspace-general-agent/TOOLS.md`

**Step 1: 新增一页简短操作手册**

文档至少包含：
- 路由唯一真相源：`channels.feishu.bindings[]`
- `accounts.*` 只放凭证，不放 agent
- `channels.feishu.agent` 若保留，仅允许作为临时兼容位
- 新增账号时必须同时补 `bindings[]`
- 变更后必须执行哪些回归测试

**Step 2: 在 `TOOLS.md` 补一句本地约定**

增加类似说明：
```markdown
### Feishu 路由约定
- 真相源只允许在 `channels.feishu.bindings[]`
- `accounts.*.agent` 不再作为长期配置项
```

**Step 3: Commit**

```bash
git add /root/.openclaw/workspace-general-agent/docs/feishu-routing-source-of-truth.md /root/.openclaw/workspace-general-agent/TOOLS.md
git commit -m "docs: document feishu routing source of truth"
```

---

## 验收标准

- `channels.feishu.bindings[]` 覆盖全部活跃 Feishu account
- `accounts.*.agent` 全部删除
- `channels.feishu.agent` 被删除，或明确标注为临时兼容位
- 主账号与各专用 Bot 的 DM 路由正确
- Feishu Doc / Bitable 工具调用不再被错误 top-level app 抢占
- `dmScope` 已设为 `per-account-channel-peer`
- 如存在群聊场景，`requireMention=true` 已评估并按需启用
- 所有变更都带备份、回归记录、可回滚点

## 失效触发条件

出现以下任一项，停止继续删层并立即回滚到上一个 commit：
- 主账号 Doc/Bitable 再次命中错误 app
- 任一 Bot 消息静默回退到 `general-agent`
- 删除 `channels.feishu.agent` 后，未绑定账号没有显式报错而是默默成功
- DM 会话出现跨账号串线

## 最小执行顺序

1. 加 `bindings[]`
2. 回归
3. 删 `accounts.main.agent`
4. 回归
5. 删全部 `accounts.*.agent`
6. 回归
7. 评估并删 `channels.feishu.agent`
8. 回归
9. 补 `dmScope` / `requireMention`
10. 文档固化
