# OpenClaw 缓存命中率 + Token 优化方案 v2.0

> **目标**：Token 消耗降低 70-85%，缓存命中率从 0% 提升到 80%+，单日成本可控可预测  
> **基于**：真实系统审计 + 三篇参考文章综合分析 + Nova 实战经验  
> **当前状态**：workspace-general-agent 约 497k tokens，缓存命中率 0%，心跳每次约 15-25k tokens

---

## 核心洞察：六大 Token 消耗来源

| 消耗来源 | 占比 | 你的实测 | 优化潜力 |
|---------|------|---------|---------|
| 上下文累积 | 40-50% | ✅ 497k workspace | 🔥 可降 80% |
| 工具输出存储 | 20-30% | ⚠️ 未审计 | 🔥 可降 60% |
| 系统提示重发 | 10-15% | ✅ 约 15k/次 | 🔥 可降 90%（缓存） |
| 多轮推理 | 10-15% | ⚠️ 未审计 | ⚠️ 可降 30% |
| 模型选型不当 | 5-10% | ❌ 未做路由 | 🔥 可降 80% |
| **心跳与后台任务** | 5-10% | ❌ **隐形杀手** | 🔥 可降 90% |

**最大发现**：
- 你当前 **没有智能模型路由**（所有任务都用同一模型）
- 你当前 **缓存命中率 0%**（未透传 Anthropic Prompt Caching 头）
- 你当前 **心跳可能在用主模型**（每次 15-25k tokens）

---

## 一、立即执行（P0）：三步降低 70% 成本

### 1.1 智能模型路由（单项最大收益：50-80%）

**核心原则**：用对的模型干对的事。

#### 三档模型定位

| 模型 | 成本 | 适用场景 | 你当前可用模型 |
|------|------|---------|---------------|
| **Haiku 级** | $1/$5 (in/out) | 心跳、简单查询、分类 | `ai98/gemini-3.1-flash-lite-preview` |
| **Sonnet 级** | $3/$15 (in/out) | 日常编程、研究、标准任务 | `xiaoro/gpt-5.4` / `sixmq/anthropic/claude-sonnet-4.6` |
| **Opus 级** | $5/$25 (in/out) | 架构决策、复杂重构 | `ccvibe/claude-opus-4-6` / `zhongzhuan-liang/claude-opus-4-6` |

#### 立即修改配置

```bash
cd /root/.openclaw

# 1. 设置全局默认为 Sonnet 级（日常主力）
openclaw models set-primary xiaoro/gpt-5.4

# 2. 设置 fallback 为 Haiku 级（降级保底）
# 注意：当前你的 fallback 是 sixmq/anthropic/claude-sonnet-4.6
# 建议改为 ai98/gemini-3.1-flash-lite-preview

# 3. 修改 openclaw.json
```

**关键配置**（`~/.openclaw/openclaw.json`）：

```json
{
  "agents": {
    "defaults": {
      "model": {
        "primary": "xiaoro/gpt-5.4",
        "fallbacks": [
          "ai98/gemini-3.1-flash-lite-preview",
          "ai98/gemini-3-flash-preview"
        ]
      }
    },
    "list": [
      {
        "id": "general-agent",
        "model": {
          "primary": "xiaoro/gpt-5.4",
          "fallbacks": ["ai98/gemini-3.1-flash-lite-preview"]
        }
      }
    ]
  },
  "channels": {
    "feishu": {
      "heartbeat": {
        "intervalMs": 3300000,
        "model": "ai98/gemini-3.1-flash-lite-preview",
        "timeoutMs": 30000
      }
    }
  }
}
```

**预期效果**：
- 心跳成本从 Opus 级降到 Haiku 级：**降低 80%**
- 日常任务用 Sonnet 级：**降低 40%**
- Opus 只在需要时手动切换：`/model ccvibe/claude-opus-4-6`

---

### 1.2 开启 Prompt Caching（降低 90% 重复成本）

**核心机制**：
- Anthropic Prompt Caching 可将重复上下文成本降至 **0.1 倍**
- 5 分钟缓存：写入 1.25x，读取 0.1x
- 1 小时缓存：写入 2x，读取 0.1x

#### 检查当前配置

```bash
cd /root/.openclaw
cat openclaw.json | jq '.models.providers[] | select(.api == "anthropic-messages") | .headers'
```

#### 必须包含的头

对于所有 Anthropic 模型的 provider，必须添加：

```json
{
  "models": {
    "providers": {
      "ccvibe": {
        "api": "anthropic-messages",
        "headers": {
          "anthropic-beta": "prompt-caching-2024-07-31"
        },
        "params": {
          "cacheRetention": "long"
        }
      },
      "zhongzhuan-liang": {
        "api": "anthropic-messages",
        "headers": {
          "anthropic-beta": "prompt-caching-2024-07-31"
        },
        "params": {
          "cacheRetention": "long"
        }
      }
    }
  }
}
```

#### 心跳间隔与缓存 TTL 对齐

**关键技巧**：将心跳间隔设为 **55 分钟**，与 60 分钟 TTL 对齐。

```json
{
  "channels": {
    "feishu": {
      "heartbeat": {
        "intervalMs": 3300000,
        "model": "ai98/gemini-3.1-flash-lite-preview"
      }
    }
  }
}
```

**数学**：
- 系统提示约 15,000 tokens
- 不缓存：每次都付 15,000 × input price
- 缓存命中：15,000 × 0.1 × input price
- **每次心跳节省 90% 的系统提示成本**

**预期效果**：
- 缓存命中率从 0% → 80%+
- 心跳成本再降 90%
- 长对话成本降低 70%

---

### 1.3 立即清理 workspace（降低 60% 启动 Token）

#### 执行清理脚本

```bash
cd /root/.openclaw/workspace-general-agent

# 创建归档目录
mkdir -p archive/{memory-old,docs,snapshots,tmp,scripts-backup,hidden-index}

# 1. 迁移归档记忆（保留最近 30 天）
find memory/archive -type f -mtime +30 -exec mv {} archive/memory-old/ \; 2>/dev/null

# 2. 迁移文档
mv docs/* archive/docs/ 2>/dev/null || true

# 3. 迁移快照
mv snapshots archive/ 2>/dev/null || true

# 4. 迁移临时文件
mv tmp archive/ 2>/dev/null || true

# 5. 迁移隐藏索引
mv .memory-ui-index.json archive/hidden-index/ 2>/dev/null || true
mv .runtime archive/hidden-index/ 2>/dev/null || true

# 6. 只保留最近 7 天的 active memory
cd memory
find . -maxdepth 1 -name "2026-*.md" -mtime +7 -exec mv {} archive/ \; 2>/dev/null

# 7. 迁移非核心脚本（保留 workflow / memory / dream 相关）
cd ../scripts
find . -type f ! -name "*workflow*" ! -name "*memory*" ! -name "*dream*" ! -name "*audit*" -exec mv {} ../archive/scripts-backup/ \; 2>/dev/null

# 8. 验证效果
cd /root/.openclaw/workspace-general-agent
python3 /tmp/token_audit.py .
```

**预期效果**：
- 启动 Token 从 497k → 150k 以内（降低 70%）
- 清理约 350k 无效 tokens

---

## 二、核心优化（P1）：分层缓存设计

### 2.1 文件层缓存（L1 内存）

**缓存对象**：
- `SOUL.md`（约 2.4k tokens）
- `USER.md`（约 0.1k tokens）
- `AGENTS.md`（约 3k tokens）
- `MEMORY.md`（约 5.8k tokens）
- `TOOLS.md`（约 1k tokens）
- `IDENTITY.md`（约 0.1k tokens）
- `HEARTBEAT.md`（约 2k tokens）
- 高频 skill 的 `SKILL.md`

**缓存键**：
```
file_cache:{absolute_path}:{mtime}:{size}
```

**TTL**：
- 静态文件（SOUL/USER/IDENTITY）：1 小时
- 半静态文件（MEMORY/AGENTS）：10 分钟
- 动态文件（HEARTBEAT）：不缓存或 1 分钟

**实现方式**（伪代码）：
```javascript
const fileCache = new Map();

async function readFileWithCache(path) {
  const stat = await fs.stat(path);
  const key = `${path}:${stat.mtime}:${stat.size}`;
  
  if (fileCache.has(key)) {
    return fileCache.get(key);
  }
  
  const content = await fs.readFile(path, 'utf-8');
  fileCache.set(key, content);
  
  // TTL 清理
  setTimeout(() => fileCache.delete(key), getTTL(path));
  
  return content;
}
```

**预期效果**：
- 避免重复磁盘 IO
- 命中率 > 90%
- 启动速度提升 50%

---

### 2.2 工具结果缓存（L2 内存/Redis）

**缓存对象**：
- `read` 文件内容
- `web_fetch` 抓取结果
- `feishu_fetch_doc` 文档内容
- `memory_search` 查询结果
- `feishu_search_doc_wiki` 搜索结果

**缓存键设计**：
```
tool_cache:read:{canonical_path}:{mtime}
tool_cache:web_fetch:{url_hash}
tool_cache:feishu_fetch_doc:{doc_token}:{version}
tool_cache:memory_search:{query_hash}:{memory_index_version}
```

**TTL**：
- 本地文件：1 小时（mtime 变化自动失效）
- 远程文档：30 分钟
- memory_search：10 分钟
- web_fetch：1 小时

**实现方式**（伪代码）：
```javascript
async function toolCallWithCache(toolName, params) {
  const cacheKey = generateCacheKey(toolName, params);
  
  // 先查缓存
  const cached = await cache.get(cacheKey);
  if (cached) {
    return { ...cached, fromCache: true };
  }
  
  // 缓存未命中，执行真实调用
  const result = await executeTool(toolName, params);
  
  // 写入缓存
  await cache.set(cacheKey, result, getTTL(toolName));
  
  return { ...result, fromCache: false };
}
```

**预期效果**：
- 同一文档/URL 重复访问时，直接返回缓存
- 命中率 > 60%
- 工具调用延迟降低 80%

---

### 2.3 语义归一缓存（L3 高级）

**核心思路**：
- 不缓存"最终回答"
- 缓存"分析底座"

**示例**：
用户问：
- "看这篇微信文章"
- "分析这个链接"
- "这篇文章讲了什么"

如果底层 URL 相同，缓存：
- 提取后的正文
- 元信息（标题、作者、发布时间）
- 初步结构分析

**缓存键**：
```
semantic_cache:article:{url_hash}:{extract_version}
semantic_cache:doc:{doc_token}:{version}
semantic_cache:task:{task_id}:{phase}
```

**TTL**：
- 1 小时

**实现方式**（伪代码）：
```javascript
async function extractArticleWithCache(url) {
  const urlHash = hash(url);
  const cacheKey = `semantic_cache:article:${urlHash}:v1`;
  
  const cached = await cache.get(cacheKey);
  if (cached) {
    return cached;
  }
  
  // 提取正文
  const article = await wechatReader.read(url);
  
  // 缓存底座
  const base = {
    title: article.title,
    author: article.author,
    content: article.content,
    extractedAt: Date.now()
  };
  
  await cache.set(cacheKey, base, 3600);
  
  return base;
}
```

**预期效果**：
- 同一文章多轮追问时，不重复提取
- 命中率 > 50%
- 重复分析成本降低 90%

---

### 2.4 Prompt 片段缓存（L4 系统级）

**核心思路**：
- 把系统 prompt 拆成组件
- 只在真正变化时重新组装

**组件示例**：
- `persona`（SOUL.md 核心）
- `channel_rules`（Feishu 规则）
- `current_policy`（AGENTS.md 核心）
- `skill_instructions`（技能说明）
- `stable_context`（USER.md + IDENTITY.md）

**缓存键**：
```
prompt_fragment:{component_name}:{content_hash}
```

**TTL**：
- 1 小时

**实现方式**（伪代码）：
```javascript
async function assemblePrompt(components) {
  const fragments = [];
  
  for (const comp of components) {
    const hash = hashContent(comp.content);
    const cacheKey = `prompt_fragment:${comp.name}:${hash}`;
    
    let fragment = await cache.get(cacheKey);
    if (!fragment) {
      fragment = await renderComponent(comp);
      await cache.set(cacheKey, fragment, 3600);
    }
    
    fragments.push(fragment);
  }
  
  return fragments.join('\n\n');
}
```

**预期效果**：
- 降低 prompt 构造时间
- 降低 token 膨胀
- 提高 Anthropic Prompt Caching 命中率

---

## 三、会话管理（P2）：主动重置

### 3.1 自动重置策略

**推荐配置**：

```json
{
  "session": {
    "autoReset": {
      "enabled": true,
      "triggers": [
        {
          "type": "context_threshold",
          "value": 0.5,
          "action": "warn"
        },
        {
          "type": "context_threshold",
          "value": 0.7,
          "action": "reset"
        },
        {
          "type": "idle_timeout",
          "value": 1800000,
          "action": "reset"
        },
        {
          "type": "daily_schedule",
          "time": "04:00",
          "action": "reset"
        }
      ]
    }
  }
}
```

**手动操作**：
- 上下文超过 50%：执行 `/compact`
- 上下文超过 70%：执行 `/new`
- 每完成一个独立任务：执行 `/reset`

**预期效果**：
- 避免上下文无限膨胀
- 长对话成本降低 60%

---

### 3.2 HEARTBEAT.md 精简

**当前问题**：
- 你的 HEARTBEAT.md 约 260 行
- 每次心跳都会注入完整内容
- 约 2k tokens

**优化方案**：

```markdown
# HEARTBEAT.md - 轻量巡检

> 目标：只做最小必要检查，无需处理回复 HEARTBEAT_OK

## 必查项

### 1. 上下文管理
- 运行 `session_status`
- 使用率 > 70%：执行 Flush

### 2. 仅关注高价值异常
- trigger/watchdog 主链路异常
- 磁盘空间 > 80%
- 影响用户可见交付的故障

---

其他维护工作由 cron 负责，不在 heartbeat 重复巡检。
```

**预期效果**：
- HEARTBEAT.md 从 2k tokens → 0.5k tokens
- 每次心跳节省 1.5k tokens
- 一天 288 次心跳节省 432k tokens

---

## 四、预算监控（P3）：止损机制

### 4.1 设置消费上限

**必做清单**：
1. 在 Anthropic/AWS 控制台设置月度和日度消费上限
2. 使用 `/usage full` 开启逐响应费用追踪
3. 用 cron 定时脚本监控当日消费，超阈值发送警报

**监控脚本**（`scripts/cost_monitor.sh`）：

```bash
#!/bin/bash

# 获取当日消费
COST=$(openclaw usage today | grep "Total" | awk '{print $2}')

# 阈值
DAILY_LIMIT=10.00

# 告警
if (( $(echo "$COST > $DAILY_LIMIT" | bc -l) )); then
  echo "⚠️ 当日消费 $COST 超过阈值 $DAILY_LIMIT"
  # 发送飞书通知
  # ...
fi
```

**cron 配置**：
```bash
# 每小时检查一次
0 * * * * /root/.openclaw/workspace-general-agent/scripts/cost_monitor.sh
```

---

### 4.2 实时监控

**使用 `/status` 查看当前消耗**：
```bash
/status
```

**期望看到**：
```
🧮 Tokens: 22 in / 564 out
🗄️ Cache: 80% hit · 12k cached, 3k new
📚 Context: 15k/200k (7%)
```

---

## 五、实施路线图

### 第一天：立即见效（P0）
1. ✅ 配置智能模型路由
2. ✅ 开启 Prompt Caching
3. ✅ 执行 workspace 清理
4. ✅ 验证效果

**预期**：
- 启动 Token 从 497k → 150k
- 心跳成本降低 90%
- 缓存命中率从 0% → 50%+

---

### 第一周：核心优化（P1）
1. ✅ 实现文件层缓存
2. ✅ 实现工具结果缓存
3. ✅ 精简 HEARTBEAT.md
4. ✅ 验证缓存命中率

**预期**：
- 缓存命中率从 50% → 80%+
- 工具调用延迟降低 80%

---

### 第二周：长效维护（P2-P3）
1. ✅ 配置自动重置
2. ✅ 实现语义归一缓存
3. ✅ 设置预算监控
4. ✅ 建立每周清理 cron

**预期**：
- 单日成本可控可预测
- Token 消耗稳定在合理区间

---

## 六、验收标准

### 最低目标（P0 完成后）
- ✅ 启动 Token < 150k
- ✅ 缓存命中率 > 50%
- ✅ 单次对话成本降低 60%
- ✅ 心跳成本降低 90%

### 理想目标（P1-P2 完成后）
- ✅ 启动 Token < 50k
- ✅ 缓存命中率 > 80%
- ✅ 单次对话成本降低 80%
- ✅ 心跳成本降低 95%

### 长期目标（P3 持续维护）
- ✅ 启动 Token 稳定在 30-50k
- ✅ 缓存命中率稳定在 80-90%
- ✅ 每月 Token 消耗可预测、可控制
- ✅ 单日成本 < $5

---

## 七、风险与注意事项

### 7.1 不能缓存的对象
- ❌ heartbeat 状态
- ❌ trigger log
- ❌ process 运行态
- ❌ task graph 当前状态
- ❌ 当日 memory 碎片

### 7.2 缓存失效策略
- 文件变化：立即失效（mtime 检查）
- 配置变更：立即失效（重启网关）
- 记忆更新：延迟失效（TTL 5-10 分钟）

### 7.3 一致性保证
- 写操作必须同时清理相关缓存
- 多层缓存清理顺序：L1 → L2 → L3 → L4
- 避免脏读：写后读延迟 < 1 秒

---

## 八、参考资料

1. **OpenClaw 30 天系列 - Day 24：性能调优**
   - 多层缓存设计
   - 并发处理
   - 资源优化

2. **OpenClaw 龙虾省钱指南**
   - Token 消耗诊断
   - 文件清理脚本
   - 缓存命中率优化

3. **一次心跳检测带上了整个"虾"生**
   - 心跳隐形成本
   - 智能模型路由
   - Nova 实战经验

4. **当前系统审计结果**
   - workspace-general-agent: 497k tokens
   - 无效文件占比: 78%
   - 缓存命中率: 0%

---

## 九、下一步行动

**立即执行**：
1. 配置智能模型路由
2. 开启 Prompt Caching
3. 执行 workspace 清理
4. 验证效果

**本周完成**：
1. 实现文件层缓存
2. 实现工具结果缓存
3. 精简 HEARTBEAT.md
4. 验证缓存命中率

**持续优化**：
1. 每周执行清理
2. 每月压缩 MEMORY.md
3. 监控 Token 消耗趋势
4. 定期审计成本分布

---

**最后更新**：2026-04-11  
**版本**：v2.0  
**状态**：待执行  
**核心改进**：
- 新增智能模型路由（单项最大收益）
- 新增心跳优化（隐形杀手）
- 新增 Prompt Caching 配置
- 新增会话自动重置
- 新增预算监控机制
