# TOOLS.md - Local Notes

Skills define _how_ tools work. This file is for _your_ specifics — the stuff that's unique to your setup.

## What Goes Here

Things like:

- Camera names and locations
- SSH hosts and aliases
- Preferred voices for TTS
- Speaker/room names
- Device nicknames
- Anything environment-specific

## Examples

```markdown
### Cameras

- living-room → Main area, 180° wide angle
- front-door → Entrance, motion-triggered

### SSH

- home-server → 192.168.1.100, user: admin

### TTS

- Preferred voice: "Nova" (warm, slightly British)
- Default speaker: Kitchen HomePod
```

## Why Separate?

Skills are shared. Your setup is yours. Keeping them apart means you can update skills without losing your notes, and share skills without leaking your infrastructure.

---
Add whatever helps you do your job. This is your cheat sheet.

---

## 🔧 已配置工具

### Context7 MCP（全代理可用）

**安装方式**: `mcporter`（home scope）  
**配置文件**: `/root/.mcporter/mcporter.json`  
**服务名**: `context7`  
**启动命令**: `context7-mcp`（由 `npm -g @upstash/context7-mcp` 安装）

**快速调用**:
```bash
# 查看 Context7 可用工具
mcporter list context7 --schema

# 先解析库 ID
mcporter call context7.resolve-library-id query="我要查 Next.js App Router" libraryName="next.js"

# 再查文档
mcporter call context7.query-docs libraryId="/vercel/next.js" query="App Router 中如何处理服务端数据获取"
```

### Tavily AI 搜索引擎

**API Key**: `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`  
**API URL**: `https://api.tavily.com`  
**技能路径**: `skills/tavily-search/`

**使用方式**:
```bash
# 命令行搜索
python3 skills/tavily-search/search.py "搜索内容" --max-results 5

# Python API
from skills.tavily_search import tavily_search
results = tavily_search("搜索内容")
```

**环境变量**:
```bash
export TAVILY_API_KEY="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"
export TAVILY_BASE_URL="https://api.tavily.com"
```

**搜索优先级**: Tavily > web_fetch > browser

---

## 🔍 搜索策略

| 场景 | 推荐工具 | 原因 |
|------|---------|------|
| 结构化信息/新闻 | **Tavily** | AI优化的摘要，结构化结果 |
| 简单静态页面 | web_fetch | 直接获取，速度快 |
| 复杂动态页面 | browser | 需要渲染和交互 |
| 实时数据 | Tavily | 最新信息聚合 |

---

## 📝 记忆管理工具

- **Memory Optimizer**: `skills/memory-optimizer/` - 记忆压缩优化
- **OpenClaw Mem**: `skills/openclaw-mem/` - Session-first 记忆策展
- **Memory System Integration**: `skills/memory-system-integration/` - 三层记忆管理整合

### Feishu 默认云文档目录（用户指定）

- folder_token: `DJ9WfQRWulkwIxdeUqqcKDvunDb`
- 链接: `https://tanghailin.feishu.cn/drive/folder/DJ9WfQRWulkwIxdeUqqcKDvunDb`
- 约定: 后续新生成的飞书云文档优先写入此目录
- 注意: 需确保该目录已对机器人可见（当前检查返回 403）

### Feishu 路由约定

- 路由唯一真相源：**根级 `bindings[]`**
- `channels.feishu.accounts.*` 只放凭证和账号级配置，不再放长期 `agent` 路由
- `channels.feishu.agent` 已确认不是正式 schema 字段，不再作为长期配置项
- 当前状态：Feishu 已补 fail-closed；若该 channel 存在 Feishu 绑定但本次请求未命中任何 binding，会直接报错 `No route binding matched...`，不再回退到默认 agent
- 新增 Feishu account 时，必须同时补对应根级 binding，并做 DM + Doc + Bitable 回归
- 可用静态校验命令：`python3 scripts/check_feishu_binding_guard.py --strict`

### Dinox 六代理共享知识库（2026-04-09 起按最新版手册）

- 唯一操作手册：`/root/.openclaw/shared-memory/dinox-shared-box.md`
- 正式盒：`六代理共享知识库`（`019d3dd9-30ce-76c1-9597-af7ef984be61`）
- 待审盒：`六代理共享知识库-待审区`（`019d700b-1161-77a2-bf37-67c4a046014e`）
- CLI 参数统一使用：`--boxes`
- 不再使用：`--box` / `--zettel_boxes`
- 正式库只允许长期复用的 canonical card / SOP / 研究结论
- `TEST` / `TMP` / 阶段汇报 / 日报快照 / 半成品 stub 禁止直接入正式库
- 写入后必须执行：`dino note detail <note_id>` 回读验收
- 若内容是否够格存在疑问：先放本地或待审盒，不直接污染正式库
