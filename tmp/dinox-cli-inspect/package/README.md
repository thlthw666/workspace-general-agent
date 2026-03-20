# Dinox CLI 使用说明（普通用户版）

`dino` 是一个命令行工具，用来管理你的 Dinox 数据（笔记、标签、卡片盒等）。

如果你不熟悉技术细节也没关系，按这份文档一步一步操作就能用。

---

## 1. 先看你要做什么

常见需求：

1. 登录账号：`dino auth login ...`
2. 同步数据：`dino sync`
3. 搜索笔记：`dino note search "关键词"`
4. 搜索待办：`dino todo search ...`
5. 新建笔记：`dino note create ...`
6. 新建标签：`dino tag add ...`
7. 新建卡片盒：`dino box add ...`
8. 看当前版本：`dino info`

---

## 2. 安装前准备

你需要先安装 Node.js（建议 LTS，且版本 >= 20）。

检查是否已安装：

```bash
node -v
npm -v
```

---

## 3. 安装方法（macOS / Windows）

## 3.1 macOS

### 方式 A：普通用户推荐（全局安装）

1. 安装 Node.js（若未安装）：

```bash
brew install node
```

2. 安装 CLI：

```bash
npm install -g @dinoxx/dinox-cli
```

3. 验证：

```bash
dino info
```

---

## 3.2 Windows

### 方式 A：普通用户推荐（全局安装）

1. 安装 Node.js（若未安装）：

```powershell
winget install OpenJS.NodeJS.LTS
```

2. 安装 CLI（PowerShell 或 CMD）：

```powershell
npm install -g @dinoxx/dinox-cli
```

3. 验证：

```powershell
dino info
```

---

## 4. 第一次使用（建议照抄）

## 第 1 步：登录

```bash
dino auth login "<你的token>"
```

## 第 2 步：同步

```bash
dino sync
```

## 第 3 步：看状态（可选）

```bash
dino auth status
```

---

## 5. 最常用命令

## 5.1 笔记

搜索笔记：

```bash
dino note search "AI"
dino note search "AI" --days 7
dino note search "AI" --from 2026-02-01 --to 2026-02-28
dino note search "AI" --box "Inbox"
dino note search --sql 'type = "crawl" AND zettel_boxes IN ("Inbox","Project")'
```

搜索待办（基于 `image_detail` 的 taskList）：

```bash
dino todo search
dino todo search "付款"
dino todo search "付款" --status uncompleted --tags "工作,财务"
dino todo search --from 2026-03-01 --to 2026-03-07 --limit 100
```

追加待办到现有笔记：

```bash
dino todo append "补交报销单"
dino todo append --note-id <note-id> --task "补交报销单" --task "整理发票"
dino todo append --tasks '["补交报销单","整理发票"]'
```

创建新的待办笔记：

```bash
dino todo create "补交报销单"
dino todo create --task "补交报销单" --task "整理发票" --title "本周财务待办"
dino todo create --tasks @./todo.txt
```

更新待办完成状态：

```bash
dino todo update <task-id> --status completed
dino todo update <task-id> --status uncompleted
```

创建笔记：

```bash
dino note create \
  --title "今天的记录" \
  --content "# 标题\n\n正文内容"
```

按 ID 查看：

```bash
dino note get <note-id>
dino note detail <note-id>
```

删除笔记（软删除）：

```bash
dino note delete <note-id>
```

## 5.2 标签

列出标签：

```bash
dino tag list
```

新增标签（两种写法都可以）：

```bash
dino tag add "工作/项目A"
dino tag add --name "工作/项目A" --emoji "🧠"
```

## 5.3 卡片盒

列出卡片盒：

```bash
dino box list
```

新增卡片盒（两种写法都可以）：

```bash
dino box add "Inbox"
dino box add --name "Inbox" --description "用于存放待整理的想法和资料"
```

`--description` 很有用：它能帮助 AI 更准确地把笔记分到正确卡片盒。

## 5.4 Prompt

```bash
dino prompt list
dino prompt add --name "周报助手" --cmd "请基于本周笔记输出一份简洁周报"
```

## 5.5 配置

查看全部配置：

```bash
dino config get
```

查看某一项：

```bash
dino config get sync.timeoutMs
```

设置某一项：

```bash
dino config set sync.timeoutMs 20000
```

---

## 6. macOS 和 Windows 的使用差异

## 6.1 路径位置不同

配置文件：

1. macOS: `~/Library/Application Support/dinox/config.json`
2. Windows: `%APPDATA%\dinox\config.json`

## 6.2 多行命令写法不同

macOS / Linux（bash/zsh）用 `\` 续行：

```bash
dino note create \
  --title "标题" \
  --content "正文"
```

Windows PowerShell 用反引号 `` ` `` 续行：

```powershell
dino note create `
  --title "标题" `
  --content "正文"
```

## 6.3 `@file` 参数在 Windows 建议加引号

比如从文件读取正文：

```bash
dino note create --title "测试" --content @./note.md
```

在 PowerShell 建议写成：

```powershell
dino note create --title "测试" --content "@.\note.md"
```

这样更稳，不容易被 shell 误解析。

---

## 7. 常见问题

## Q1：报错 `Missing persisted userId. Run dino auth login first.`

你还没有完成登录。执行：

```bash
dino auth login "<token>"
```

## Q2：创建笔记时报 `Unknown tags` 或 `Unknown zettel box names`

说明你填的标签/卡片盒不存在，先创建再重试：

```bash
dino tag add "你的标签"
dino box add "你的卡片盒"
```

---

## 8. 完整命令参数参考

## 8.1 全局参数（适用于 CLI）

以下参数可放在命令前后使用，例如：`dino --json auth status`。

| 参数 | 类型 | 说明 |
| --- | --- | --- |
| `--json` | flag | 输出 machine-readable YAML（仅被支持该参数的命令读取）。 |
| `--offline` | flag | 跳过 connect/sync，仅用本地缓存（仅被支持该参数的命令读取）。 |
| `--sync-timeout <ms>` | integer | 覆盖连接/同步超时毫秒，必须是正整数。 |
| `--verbose` | flag | 预留 verbose 开关。 |

## 8.2 `auth` 命令

### `dino auth login <token>`

保存授权信息并验证连接。

| 参数 | 必填 | 说明 |
| --- | --- | --- |
| `<token>` | 是 | 登录 token，直接传 token 字符串（不需要 `Bearer` 前缀）。 |

支持全局参数：`--json`、`--sync-timeout`

### `dino auth logout`

清理已保存登录信息。

| 选项 | 必填 | 说明 |
| --- | --- | --- |
| `--clear-local-db` | 否 | 同时删除本地 SQLite 数据库。 |

### `dino auth status`

查看当前登录与同步状态。

支持全局参数：`--json`、`--offline`、`--sync-timeout`

## 8.3 `sync` 命令

### `dino sync`

连接并执行同步。

支持全局参数：`--json`、`--sync-timeout`

## 8.4 `note` 命令

### `dino note search [query]`

按关键词/标签/创建时间搜索笔记。

| 参数 | 必填 | 说明 |
| --- | --- | --- |
| `[query]` | 否 | 搜索关键词。可为空。 |

| 选项 | 必填 | 说明 |
| --- | --- | --- |
| `--tags <expr>` | 否 | 标签表达式，支持 `AND` / `OR` / `NOT` 与括号。 |
| `--from <date>` | 否 | 创建时间起点，支持 `YYYY-MM-DD` 或 ISO datetime。 |
| `--to <date>` | 否 | 创建时间终点，支持 `YYYY-MM-DD` 或 ISO datetime。 |
| `--days <n>` | 否 | 最近 N 天（按 `created_at`），不能与 `--from/--to` 同时使用。 |
| `--box <string\|@file>` | 否 | 按卡片盒名称筛选（支持 JSON 数组或逗号/换行分隔）；会自动解析为 box id 查询。 |
| `--sql <expr>` | 否 | SQL 风格条件表达式；仅支持字段 `id/content_md/summary/tags/zettel_boxes/created_at/type`，其中 `zettel_boxes` 按名称自动转 id。只支持只读 WHERE 条件（禁止 `INSERT/UPDATE/DELETE`、注释和多语句）。 |
| `--include-deleted` | 否 | 包含软删除笔记。 |

支持全局参数：`--offline`、`--sync-timeout`

### `dino note get <id>`

按 ID 获取笔记基础信息。

| 参数 | 必填 | 说明 |
| --- | --- | --- |
| `[id]` | 否 | 单个笔记 ID（可与 `--ids` 组合，去重后批量更新）。 |

支持全局参数：`--json`、`--offline`、`--sync-timeout`

### `dino note detail [id]`

按 ID 获取笔记完整详情，支持批量读取。

| 参数 | 必填 | 说明 |
| --- | --- | --- |
| `[id]` | 否 | 单个笔记 ID（可与 `--ids` 组合，去重后批量读取）。 |

| 选项 | 必填 | 说明 |
| --- | --- | --- |
| `--ids <string\|@file>` | 否 | 笔记 ID 列表（JSON 数组或逗号/换行分隔）。 |

说明：`[id]` 与 `--ids` 至少提供一个。

支持全局参数：`--offline`、`--sync-timeout`

### `dino note create --title <string> --content <string|@file> [options]`

创建笔记。

| 选项 | 必填 | 说明 |
| --- | --- | --- |
| `--title <string>` | 是 | 笔记标题。 |
| `--content <string|@file>` | 是 | Markdown 内容，可传 `@文件路径`。 |
| `--type <note\|crawl>` | 否 | 笔记类型，默认 `crawl`。 |
| `--tags <string\|@file>` | 否 | 标签列表（JSON 数组或逗号/换行分隔）。 |
| `--zettel_boxes <string\|@file>` | 否 | 卡片盒名称列表（JSON 数组或逗号/换行分隔）。 |

支持全局参数：`--json`、`--offline`、`--sync-timeout`

### `dino note update [id] [options]`

按 ID 更新笔记标签/卡片盒（全量替换）。

| 参数 | 必填 | 说明 |
| --- | --- | --- |
| `<id>` | 是 | 笔记 ID。 |

| 选项 | 必填 | 说明 |
| --- | --- | --- |
| `--ids <string\|@file>` | 否 | 批量更新的笔记 ID 列表（JSON 数组或逗号/换行分隔）。 |
| `--tags <string\|@file>` | 否 | 标签列表（JSON 数组或逗号/换行分隔）。传 `[]` 可清空标签。 |
| `--boxes <string\|@file>` | 否 | 卡片盒名称列表（JSON 数组或逗号/换行分隔）。传 `[]` 可清空卡片盒。 |

说明：`<id>` 与 `--ids` 至少提供一个；`--tags` 与 `--boxes` 至少提供一个。

支持全局参数：`--json`、`--offline`、`--sync-timeout`

### `dino note delete <id>`

软删除笔记（`is_del=1`）。

| 参数 | 必填 | 说明 |
| --- | --- | --- |
| `<id>` | 是 | 笔记 ID。 |

支持全局参数：`--json`、`--offline`、`--sync-timeout`

## 8.5 `tag` 命令

### `dino tag list`

列出标签。

| 选项 | 必填 | 说明 |
| --- | --- | --- |
| `--json` | 否 | 输出 machine-readable YAML。 |
| `--offline` | 否 | 跳过 connect/sync，仅用本地缓存。 |
| `--sync-timeout <ms>` | 否 | 覆盖连接/同步超时毫秒。 |

### `dino tag add [name] [options]`

新增标签。

| 参数 | 必填 | 说明 |
| --- | --- | --- |
| `[name]` | 否 | 标签名/路径（支持斜杠层级）。 |

| 选项 | 必填 | 说明 |
| --- | --- | --- |
| `--name <string>` | 否 | 标签名/路径，可替代位置参数 `[name]`。 |
| `--emoji <string>` | 否 | 标签 emoji。 |
| `--json` | 否 | 输出 machine-readable YAML。 |
| `--offline` | 否 | 跳过 connect/sync，仅用本地缓存。 |
| `--sync-timeout <ms>` | 否 | 覆盖连接/同步超时毫秒。 |

说明：`[name]` 与 `--name` 至少提供一个；若两者都提供且值不同会报错。

## 8.6 `box` 命令

### `dino box list`

列出卡片盒。

| 选项 | 必填 | 说明 |
| --- | --- | --- |
| `--offline` | 否 | 跳过 connect/sync，仅用本地缓存。 |
| `--sync-timeout <ms>` | 否 | 覆盖连接/同步超时毫秒。 |

### `dino box add [name] [options]`

新增卡片盒。

| 参数 | 必填 | 说明 |
| --- | --- | --- |
| `[name]` | 否 | 卡片盒名称。 |

| 选项 | 必填 | 说明 |
| --- | --- | --- |
| `--name <string>` | 否 | 卡片盒名称，可替代位置参数 `[name]`。 |
| `--description <string>` | 否 | 用途说明（可帮助 AI 路由笔记）。 |
| `--color <string>` | 否 | 卡片盒颜色。 |
| `--json` | 否 | 输出 machine-readable YAML。 |
| `--offline` | 否 | 跳过 connect/sync，仅用本地缓存。 |
| `--sync-timeout <ms>` | 否 | 覆盖连接/同步超时毫秒。 |

说明：`[name]` 与 `--name` 至少提供一个；若两者都提供且值不同会报错。

## 8.7 `prompt` 命令

### `dino prompt list`

列出 Prompt（`name` 与 `cmd`）。

| 选项 | 必填 | 说明 |
| --- | --- | --- |
| `--offline` | 否 | 跳过 connect/sync，仅用本地缓存。 |
| `--sync-timeout <ms>` | 否 | 覆盖连接/同步超时毫秒。 |

### `dino prompt add [options]`

新增 Prompt（写入 `c_cmd`）。

| 选项 | 必填 | 说明 |
| --- | --- | --- |
| `--name <string>` | 是 | Prompt 名称。 |
| `--cmd <string>` | 是 | Prompt 指令内容。 |
| `--json` | 否 | 输出 machine-readable YAML。 |
| `--offline` | 否 | 跳过 connect/sync，仅用本地缓存。 |
| `--sync-timeout <ms>` | 否 | 覆盖连接/同步超时毫秒。 |

## 8.8 `config` 命令

### `dino config get [key]`

读取配置（输出 YAML）。

| 参数 | 必填 | 说明 |
| --- | --- | --- |
| `[key]` | 否 | 配置键（点路径）；不传则返回全部配置。 |

可读 key：

```text
sync.timeoutMs
```

### `dino config set <key> <value>`

写入配置。

| 参数 | 必填 | 说明 |
| --- | --- | --- |
| `<key>` | 是 | 配置键（点路径）。 |
| `<value>` | 是 | 配置值。 |

可写 key：

```text
sync.timeoutMs    (必须为正整数)
```

## 8.9 `info` 命令

### `dino info`

显示 CLI 版本信息。

支持全局参数：`--json`

## 8.10 `todo` 命令

### `dino todo search [query]`

搜索待办任务（任务来源：`c_note.image_detail` 中的 taskItem/taskList）。

| 参数 | 必填 | 说明 |
| --- | --- | --- |
| `[query]` | 否 | 按任务文本模糊匹配（不区分大小写）。 |

| 选项 | 必填 | 说明 |
| --- | --- | --- |
| `--status <status>` | 否 | 任务状态：`all` / `completed` / `uncompleted`（默认 `all`）。 |
| `--tags <string\|@file>` | 否 | 任务标签筛选（JSON 数组或逗号/换行分隔），任务需包含全部标签。 |
| `--from <date>` | 否 | 任务时间范围起点（`YYYY-MM-DD` 或 ISO datetime）。 |
| `--to <date>` | 否 | 任务时间范围终点（`YYYY-MM-DD` 或 ISO datetime）。 |
| `--days <n>` | 否 | 最近 N 天（不能与 `--from/--to` 同时使用）。 |
| `--limit <n>` | 否 | 返回任务数上限（默认 `50`，最大 `500`）。 |
| `--scan-limit <n>` | 否 | 扫描 `c_note` 行数上限（默认 `200`，最大 `5000`）。 |
| `--include-deleted` | 否 | 包含软删除笔记中的任务。 |

输出结构说明（AI 友好）：

- 顶层包含 `meta`（查询条件回显、返回数量、是否截断）与 `tasks`（任务数组）。
- 每条任务包含 `task_key`、`note_id`、`note_title`、`status`、层级关系与时间字段。

支持全局参数：`--offline`、`--sync-timeout`

### `dino todo append [task]`

向笔记末尾追加一个或多个待办任务。

说明：

- `content_json` 是真源，`image_detail` 会从更新后的 `content_json` 派生回写。
- 若不传 `--note-id`，默认选择 `image_detail` 非空且不为 `[]` 的最新笔记（按 `created_at` 降序）。
- 若笔记末尾已有 `taskList`，会并入该 `taskList`；否则在末尾创建新的 `taskList`。

| 参数 | 必填 | 说明 |
| --- | --- | --- |
| `[task]` | 否 | 单个任务文本。 |

| 选项 | 必填 | 说明 |
| --- | --- | --- |
| `--task <text>` | 否 | 任务文本（可重复传入）。 |
| `--tasks <string\|@file>` | 否 | 任务列表（JSON 数组或逗号/换行分隔）。 |
| `--note-id <id>` | 否 | 指定目标笔记 ID。 |

说明：`[task]`、`--task`、`--tasks` 至少提供一个。

支持全局参数：`--offline`、`--sync-timeout`

### `dino todo create [task]`

创建一篇新笔记，并写入一个或多个待办任务。

说明：

- `content_json` 是真源，`image_detail` 从 `content_json` 派生回写。
- 默认自动生成总结性标题（可用 `--title` 覆盖）。

| 参数 | 必填 | 说明 |
| --- | --- | --- |
| `[task]` | 否 | 单个任务文本。 |

| 选项 | 必填 | 说明 |
| --- | --- | --- |
| `--task <text>` | 否 | 任务文本（可重复传入）。 |
| `--tasks <string\|@file>` | 否 | 任务列表（JSON 数组或逗号/换行分隔）。 |
| `--title <string>` | 否 | 自定义笔记标题。 |

说明：`[task]`、`--task`、`--tasks` 至少提供一个。

支持全局参数：`--offline`、`--sync-timeout`

### `dino todo update <taskId> --status <status>`

更新任务完成状态（按 taskId 定位）。

说明：

- 只接受合法状态值：`completed` / `uncompleted`（兼容 `done` / `undone` / `true` / `false` / `1` / `0`）。
- `content_json` 是真源，更新后会同步回写 `image_detail`、`content_md`、`content_text`。
- 若同一个 taskId 出现在多篇笔记，会报错并拒绝更新（避免误改）。

| 参数 | 必填 | 说明 |
| --- | --- | --- |
| `<taskId>` | 是 | 任务 ID。 |

| 选项 | 必填 | 说明 |
| --- | --- | --- |
| `--status <status>` | 是 | 目标状态。 |

支持全局参数：`--offline`、`--sync-timeout`

---

## 9. MCP Server 与 Cursor 配置

`dino mcp serve` 会启动一个 HTTP JSON-RPC 服务，提供 Dinox 的 MCP tools 给 AI 客户端调用。

### 9.1 启动 MCP 服务

默认监听本机 `127.0.0.1:45137`：

```bash
dino mcp serve
```

手动指定端口：

```bash
dino mcp serve --host 127.0.0.1 --port 45137
```

### 9.2 局域网访问与鉴权

当 `--host` 为非回环地址（例如 `0.0.0.0`）时，必须提供 token：

```bash
dino mcp serve --host 0.0.0.0 --port 45137 --token "<your-token>"
```

也可以使用环境变量：

```bash
export DINOX_MCP_TOKEN="<your-token>"
dino mcp serve --host 0.0.0.0 --port 45137
```

请求头支持：

1. `Authorization: Bearer <token>`
2. `x-dinox-token: <token>`

### 9.3 快速连通性验证（curl）

初始化握手：

```bash
curl -X POST http://127.0.0.1:45137 \
  -H 'content-type: application/json' \
  --data '{"jsonrpc":"2.0","id":1,"method":"initialize","params":{}}'
```

列出 tools：

```bash
curl -X POST http://127.0.0.1:45137 \
  -H 'content-type: application/json' \
  --data '{"jsonrpc":"2.0","id":2,"method":"tools/list","params":{}}'
```

调用 tools（示例：搜索笔记）：

```bash
curl -X POST http://127.0.0.1:45137 \
  -H 'content-type: application/json' \
  --data '{"jsonrpc":"2.0","id":3,"method":"tools/call","params":{"name":"dinox_search_notes","arguments":{"query":"dinox","limit":5}}}'
```

### 9.4 Cursor 配置示例

可在以下位置创建 MCP 配置文件（任选其一）：

1. 项目级：`.cursor/mcp.json`
2. 全局：`~/.cursor/mcp.json`

推荐配置（带 token）：

```json
{
  "mcpServers": {
    "dinox": {
      "url": "http://127.0.0.1:45137",
      "headers": {
        "Authorization": "Bearer ${env:DINOX_MCP_TOKEN}"
      }
    }
  }
}
```

若本地仅回环访问且不启用 token，可去掉 `headers` 字段。

### 9.5 常见问题

- 报错 `--token (or DINOX_MCP_TOKEN) is required when --host is non-loopback`：表示你使用了非回环 host，但没提供 token。
- 返回 `401 Unauthorized`：检查请求头 token 是否与启动服务时一致。
- 端口冲突：改用 `--port` 指定其他高位端口。

---

## 10. 查看帮助

随时可以看帮助：

```bash
dino --help
dino <命令> --help
dino <命令> <子命令> --help
```

例如：

```bash
dino note --help
dino note create --help
```

---

## 11. GitHub Action 自动发布 npm

仓库已内置工作流：`/Users/shanks/Documents/GitHub/dinox-cli/.github/workflows/publish-npm.yml`

### 11.1 先配置 Secret

在 GitHub 仓库设置里添加：

- `NPM_TOKEN`：npm 的 publish token（建议使用 granular token，并开启 bypass 2FA）

### 11.2 手动触发发布

1. 打开 GitHub 仓库 → **Actions** → **Publish NPM**
2. 点击 **Run workflow**
3. 选择参数：
   - `dry_run`：`true` 只做演练，不真正发布
   - `run_tests`：`true` 时会先执行测试

### 11.3 Push 自动触发

- 每次 push 到默认分支（当前为 `main`）会自动触发发布流程
- 为兼容分支命名迁移，workflow 也监听 `master`，但发布阶段会只允许默认分支执行
- 为防止递归触发，workflow 会跳过 `github-actions[bot]` 自己提交的版本 bump commit

### 11.4 工作流行为

- 只允许在仓库默认分支执行发布（默认分支改名后无需改 workflow 逻辑）
- 调用仓库脚本 `publish-npm.sh` 自动递增 patch 版本并发布
- 发布成功后自动提交 `package.json` 版本变更、打 `vX.Y.Z` tag 并 push 回仓库
