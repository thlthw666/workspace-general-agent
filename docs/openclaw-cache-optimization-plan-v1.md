# OpenClaw 缓存命中率优化方案 v1.0

> **目标**：将 Token 消耗降低 60-80%，缓存命中率从 0% 提升到 70%+  
> **基于**：真实系统审计 + 两篇参考文章综合分析  
> **当前状态**：workspace-general-agent 约 497k tokens，缓存命中率 0%

---

## 一、当前问题诊断

### 1.1 Token 消耗分布（实测数据）

| 分类 | Token 数 | 占比 | 是否必要 |
|------|---------|------|---------|
| other | 136,424 | 27.5% | ❌ 大部分非必要 |
| memory/archive | 114,451 | 23.0% | ❌ 归档记忆不应每次加载 |
| memory/active | 102,635 | 20.7% | ⚠️ 部分必要，需优化 |
| scripts | 59,001 | 11.9% | ⚠️ 大部分不应注入上下文 |
| docs | 24,777 | 5.0% | ❌ 文档不应注入 |
| hidden-index | 19,600 | 3.9% | ❌ 索引文件不应注入 |
| skills | 18,111 | 3.6% | ✅ 必要，但需按需加载 |
| core-config | 11,292 | 2.3% | ✅ 必要 |
| tasks | 10,633 | 2.1% | ⚠️ 仅当前任务必要 |

**核心问题**：
1. **无效文件占比 78%**（other + archive + docs + hidden-index + 大部分 scripts）
2. **缓存命中率 0%**（代理未透传 Anthropic Prompt Caching 头）
3. **重复加载**（多 workspace 重复配置、归档记忆重复扫描）

---

## 二、优化方案（分 4 个层次）

### P0：立即清理（预计降低 60% Token）

#### 动作 A：迁移非必要文件
```bash
cd /root/.openclaw/workspace-general-agent

# 创建归档目录
mkdir -p archive/{memory-old,docs,snapshots,tmp,scripts-backup}

# 迁移归档记忆（保留最近 30 天）
find memory/archive -type f -mtime +30 -exec mv {} archive/memory-old/ \;

# 迁移文档
mv docs/* archive/docs/ 2>/dev/null || true

# 迁移快照
mv snapshots archive/ 2>/dev/null || true

# 迁移临时文件
mv tmp archive/ 2>/dev/null || true

# 迁移隐藏索引（不删除，但移出 workspace）
mv .memory-ui-index.json archive/

# 迁移非核心脚本（保留 workflow / memory 相关）
find scripts -type f ! -name "*workflow*" ! -name "*memory*" ! -name "*dream*" -exec mv {} archive/scripts-backup/ \;
```

**预期效果**：
- 清理约 **300k tokens**
- 启动 Token 从 497k → 200k 以内

---

#### 动作 B：优化 memory 层
```bash
# 只保留最近 7 天的 active memory
cd memory
find . -maxdepth 1 -name "2026-*.md" -mtime +7 -exec mv {} archive/ \;

# 压缩 MEMORY.md（当前 40k tokens，建议压缩到 15k 以内）
# 手动执行：保留核心决策、偏好、长期事实，删除过程日志
```

**预期效果**：
- 再清理约 **80k tokens**
- 启动 Token 从 200k → 120k 以内

---

#### 动作 C：排除 .gitignore 式规则
在 `~/.openclaw/openclaw.json` 中添加：
```json
{
  "agents": {
    "defaults": {
      "workspace": {
        "exclude": [
          "archive/**",
          "tmp/**",
          "snapshots/**",
          ".*.json",
          "*.log",
          "*.bak",
          "docs/**",
          "memory/archive/**"
        ]
      }
    }
  }
}
```

**注意**：当前 OpenClaw 可能不支持此配置，需验证。如不支持，改用物理迁移。

---

### P1：开启缓存（预计降低 70% 重复成本）

#### 1. 检查当前代理配置
```bash
cd /root/.openclaw
cat openclaw.json | jq '.models.providers'
```

#### 2. 确认是否透传缓存头
对于使用 Anthropic 模型的 provider，必须包含：
```json
{
  "models": {
    "providers": {
      "your-provider": {
        "api": "anthropic-messages",
        "headers": {
          "anthropic-beta": "prompt-caching-2024-07-31"
        }
      }
    }
  }
}
```

#### 3. 验证缓存生效
```bash
# 发起一次对话后执行
/status

# 期望看到：
# 🗄️ Cache: 70%+ hit · XXk cached, XXk new
```

**如果缓存仍为 0%**：
- 检查代理是否支持 Anthropic Prompt Caching
- 改用官方直连 API
- 联系代理服务商开启缓存透传

---

### P2：分层缓存设计（治本方案）

#### 2.1 文件层缓存（L1 内存）

**缓存对象**：
- `SOUL.md`
- `USER.md`
- `AGENTS.md`
- `MEMORY.md`
- `TOOLS.md`
- `IDENTITY.md`
- `HEARTBEAT.md`
- 高频 skill 的 `SKILL.md`

**缓存键**：
```
file_cache:{absolute_path}:{mtime}:{size}
```

**TTL**：
- 静态文件：1 小时
- 半静态文件（MEMORY.md）：5 分钟
- 动态文件（HEARTBEAT.md）：不缓存

**实现方式**：
- 在 OpenClaw 启动时，预加载核心文件到内存
- 每次读取前检查 mtime，未变化则直接返回缓存

**预期效果**：
- 避免重复磁盘 IO
- 命中率 > 90%

---

#### 2.2 工具结果缓存（L2 Redis/内存）

**缓存对象**：
- `read` 文件内容
- `web_fetch` 抓取结果
- `feishu_fetch_doc` 文档内容
- `memory_search` 查询结果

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

**实现方式**：
- 在工具调用前，先查缓存
- 缓存未命中，执行真实调用并写入缓存
- 返回结果时标记是否来自缓存

**预期效果**：
- 同一文档/URL 重复访问时，直接返回缓存
- 命中率 > 60%

---

#### 2.3 语义归一缓存（L3 高级）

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
```

**TTL**：
- 1 小时

**实现方式**：
- 在 `wechat-reader` / `web_fetch` 返回后，写入语义缓存
- 后续相同 URL 请求，直接返回缓存的提取结果
- 不同问题可以基于同一底座生成不同回答

**预期效果**：
- 同一文章多轮追问时，不重复提取
- 命中率 > 50%

---

#### 2.4 Prompt 片段缓存（L4 系统级）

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

**实现方式**：
- 在 prompt 组装时，先检查各组件是否有缓存
- 未变化的组件直接复用序列化结果
- 只重新生成变化的部分

**预期效果**：
- 降低 prompt 构造时间
- 降低 token 膨胀
- 提高 Anthropic Prompt Caching 命中率

---

### P3：长效维护（持续优化）

#### 3.1 每周清理
```bash
# 每周日执行
cd /root/.openclaw/workspace-general-agent

# 清理 7 天前的 active memory
find memory -maxdepth 1 -name "2026-*.md" -mtime +7 -exec mv {} memory/archive/ \;

# 清理 30 天前的归档记忆
find memory/archive -type f -mtime +30 -exec rm {} \;

# 清理临时文件
rm -rf tmp/*

# 清理快照
find snapshots -type f -mtime +7 -exec rm {} \;
```

#### 3.2 对话中维护
- 对话超过 8 轮：执行 `/compact`
- Context 超过 40%：执行 `/new`
- 每次长对话后：检查 `/status`

#### 3.3 MEMORY.md 压缩
- 每月执行一次手动压缩
- 保留：核心决策、偏好、长期事实
- 删除：过程日志、临时结论、已归档事项

---

## 三、实施顺序

### 第一步：立即清理（今天完成）
1. 执行动作 A：迁移非必要文件
2. 执行动作 B：优化 memory 层
3. 验证启动 Token 是否降到 120k 以内

### 第二步：开启缓存（明天完成）
1. 检查代理配置
2. 确认缓存头透传
3. 验证缓存命中率是否 > 0%

### 第三步：文件层缓存（本周完成）
1. 实现 L1 内存缓存
2. 验证命中率 > 90%

### 第四步：工具结果缓存（下周完成）
1. 实现 L2 工具缓存
2. 验证命中率 > 60%

### 第五步：语义归一缓存（按需）
1. 实现 L3 语义缓存
2. 验证命中率 > 50%

### 第六步：Prompt 片段缓存（按需）
1. 实现 L4 prompt 缓存
2. 验证 Anthropic Prompt Caching 命中率提升

---

## 四、验收标准

### 最低目标（P0 完成后）
- ✅ 启动 Token < 120k
- ✅ 缓存命中率 > 0%
- ✅ 单次对话成本降低 60%

### 理想目标（P1-P2 完成后）
- ✅ 启动 Token < 50k
- ✅ 缓存命中率 > 70%
- ✅ 单次对话成本降低 80%

### 长期目标（P3 持续维护）
- ✅ 启动 Token 稳定在 30-50k
- ✅ 缓存命中率稳定在 70-90%
- ✅ 每月 Token 消耗可预测、可控制

---

## 五、风险与注意事项

### 5.1 不能缓存的对象
- ❌ heartbeat 状态
- ❌ trigger log
- ❌ process 运行态
- ❌ task graph 当前状态
- ❌ 当日 memory 碎片

### 5.2 缓存失效策略
- 文件变化：立即失效（mtime 检查）
- 配置变更：立即失效（重启网关）
- 记忆更新：延迟失效（TTL 5-10 分钟）

### 5.3 一致性保证
- 写操作必须同时清理相关缓存
- 多层缓存清理顺序：L1 → L2 → L3 → L4
- 避免脏读：写后读延迟 < 1 秒

---

## 六、监控指标

### 6.1 核心指标
- 启动 Token 数
- 缓存命中率
- 单次对话 Token 消耗
- 单次对话成本

### 6.2 监控命令
```bash
# 查看当前状态
/status

# 审计 Token 分布
python3 /tmp/token_audit.py /root/.openclaw/workspace-general-agent

# 查看缓存统计（需实现）
openclaw cache stats
```

---

## 七、参考资料

1. **OpenClaw 30 天系列 - Day 24：性能调优**
   - 多层缓存设计
   - 并发处理
   - 资源优化

2. **OpenClaw 龙虾省钱指南**
   - Token 消耗诊断
   - 文件清理脚本
   - 缓存命中率优化

3. **当前系统审计结果**
   - workspace-general-agent: 497k tokens
   - 无效文件占比: 78%
   - 缓存命中率: 0%

---

## 八、下一步行动

**立即执行**：
1. 运行清理脚本（动作 A + B）
2. 验证 Token 降低效果
3. 检查缓存配置

**本周完成**：
1. 实现文件层缓存
2. 验证缓存命中率

**持续优化**：
1. 每周执行清理
2. 每月压缩 MEMORY.md
3. 监控 Token 消耗趋势

---

**最后更新**：2026-04-11  
**版本**：v1.0  
**状态**：待执行
