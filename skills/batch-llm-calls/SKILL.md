---
name: batch-llm-calls
description: Use when user explicitly says "集中调用" to batch multiple LLM requests into a single call for cost savings
---

# 批量 LLM 调用优化器

## Overview

**触发关键词："集中调用"**

当用户明确说"集中调用"时，通过批处理、请求合并和延迟批量投递，将多次模型调用合并为一次，显著降低按次计费成本。

**核心原则：** 用户说"集中调用"才启用，否则不使用本技能。

## When to Use

```dot
digraph when_to_use {
    "多个相关任务？" [shape=diamond];
    "可以延迟响应？" [shape=diamond];
    "按次计费？" [shape=diamond];
    "使用本技能" [shape=box];
    "直接调用" [shape=box];
    
    "按次计费？" -> "多个相关任务？" [label="是"];
    "多个相关任务？" -> "可以延迟响应？" [label="是"];
    "可以延迟响应？" -> "使用本技能" [label="是"];
    "按次计费？" -> "直接调用" [label="否"];
    "多个相关任务？" -> "直接调用" [label="否"];
    "可以延迟响应？" -> "直接调用" [label="否"];
}
```

**Use when:**
- 需要连续问多个相关问题
- 处理批量相似任务（分析多个文件、总结多个段落）
- 非实时场景，可接受延迟响应
- 按次计费，希望降低成本

**Don't use when:**
- 需要即时响应（实时聊天）
- 单次复杂任务无法拆分
- 流式输出场景

## 三种核心策略

### 1. 批处理（Batching）

将多个独立问题合并为一次调用：

```typescript
// ❌ 浪费：3 次调用
model("总结段落A")
model("总结段落B")
model("总结段落C")

// ✅ 省钱：1 次调用
model(`请分别总结以下3个段落：

段落A：[内容]
段落B：[内容]  
段落C：[内容]

要求：分别输出3个总结，用 --- 分隔`)
```

**节省：67%（3个问题）→ 90%（10个问题）**

---

### 2. 合并连续请求（Request Merging）

自动检测并合并用户连续提出的相关问题：

```typescript
// 用户连续提问
用户: "北京天气"
用户: "上海呢"
用户: "广州呢"

// 自动合并为
model("北京、上海、广州今天的天气分别是？")
```

**实现要点：**
- 设置合并窗口（如 5 秒）
- 检测指代词（"呢"、"那"、"它"）
- 相似主题自动归类

---

### 3. 延迟批量（Deferred Batching）

收集一段时间内的请求，满批或超时时统一处理：

```
时间线：
T+0s   用户A提问 → 进入队列
T+2s   用户B提问 → 进入队列
T+4s   用户C提问 → 进入队列
T+5s   [批量触发：满3个或超时5秒]
       ↓
       一次调用处理全部
       ↓
       分别返回结果
```

**适合：** 后台任务、数据分析、非实时问答

---

## 快速使用

### 方式 1：直接批处理（推荐）

```typescript
import { batchProcess } from './batch-llm.js';

const questions = [
  "分析文件A的性能问题",
  "分析文件B的安全漏洞", 
  "分析文件C的代码规范"
];

// 1 次调用，3 个结果
const results = await batchProcess(questions, {
  maxBatchSize: 5,      // 每批最多5个
  outputFormat: 'json'  // 要求JSON格式返回
});
```

### 方式 2：队列批量（延迟模式）

```typescript
import { BatchedQueue } from './batch-llm.js';

const queue = new BatchedQueue({
  maxBatchSize: 10,     // 满10个触发
  maxWaitMs: 5000,      // 或等5秒
  onBatch: async (items) => {
    // 批量处理
    return await model.batchGenerate(items);
  }
});

// 添加任务（自动批量）
queue.add("任务1");
queue.add("任务2");
queue.add("任务3");
// ... 满10个或5秒后自动执行
```

---

## 实现代码

### batch-llm.js

```javascript
/**
 * LLM 批量调用优化器
 * 合并多次调用为一次，降低按次计费成本
 */

class BatchLLM {
  constructor(options = {}) {
    this.maxBatchSize = options.maxBatchSize || 5;
    this.maxTokens = options.maxTokens || 4000;
    this.model = options.model;
  }

  /**
   * 批处理多个问题
   * @param {string[]} questions - 问题列表
   * @param {object} options - 配置
   * @returns {Promise<string[]>} - 答案列表
   */
  async batchProcess(questions, options = {}) {
    if (!questions || questions.length === 0) return [];
    if (questions.length === 1) {
      return [await this.model(questions[0])];
    }

    const format = options.outputFormat || 'numbered';
    const prompt = this._buildBatchPrompt(questions, format);
    
    const response = await this.model(prompt);
    return this._parseBatchResponse(response, questions.length, format);
  }

  /**
   * 构建批量提示词
   */
  _buildBatchPrompt(questions, format) {
    const items = questions.map((q, i) => `${i + 1}. ${q}`).join('\n');
    
    if (format === 'json') {
      return `请逐一回答以下 ${questions.length} 个问题，返回JSON格式：
[${items}]

要求：
{
  "results": [
    {"index": 1, "answer": "..."},
    {"index": 2, "answer": "..."},
    ...
  ]
}`;
    }
    
    return `请逐一回答以下 ${questions.length} 个问题：

${items}

要求：
1. 每个问题单独回答
2. 用 "---" 分隔不同问题的答案
3. 保持回答顺序与问题一致`;
  }

  /**
   * 解析批量响应
   */
  _parseBatchResponse(response, count, format) {
    if (format === 'json') {
      try {
        const data = JSON.parse(response);
        return data.results.map(r => r.answer);
      } catch (e) {
        // JSON解析失败，尝试文本分割
      }
    }
    
    // 文本分割模式
    return response.split(/\n?---\n?/).map(s => s.trim()).filter(Boolean);
  }
}

/**
 * 延迟批量队列
 */
class BatchedQueue {
  constructor(options = {}) {
    this.maxBatchSize = options.maxBatchSize || 5;
    this.maxWaitMs = options.maxWaitMs || 3000;
    this.onBatch = options.onBatch;
    this.queue = [];
    this.timer = null;
  }

  add(item) {
    return new Promise((resolve, reject) => {
      this.queue.push({ item, resolve, reject });
      
      if (this.queue.length >= this.maxBatchSize) {
        this._flush();
      } else if (!this.timer) {
        this.timer = setTimeout(() => this._flush(), this.maxWaitMs);
      }
    });
  }

  async _flush() {
    if (this.queue.length === 0) return;
    
    clearTimeout(this.timer);
    this.timer = null;
    
    const batch = this.queue.splice(0, this.maxBatchSize);
    const items = batch.map(b => b.item);
    
    try {
      const results = await this.onBatch(items);
      batch.forEach((b, i) => b.resolve(results[i]));
    } catch (error) {
      batch.forEach(b => b.reject(error));
    }
  }
}

/**
 * 连续请求合并器
 */
class RequestMerger {
  constructor(options = {}) {
    this.windowMs = options.windowMs || 3000;  // 合并窗口
    this.maxItems = options.maxItems || 5;
    this.buffer = [];
    this.timer = null;
    this.onMerged = options.onMerged;
  }

  /**
   * 添加请求，可能触发合并
   */
  push(request) {
    // 检查是否可合并（相似主题、指代关系）
    if (this._canMerge(request)) {
      this.buffer.push(request);
      
      if (this.buffer.length >= this.maxItems) {
        return this._mergeNow();
      }
      
      // 延迟合并
      clearTimeout(this.timer);
      this.timer = setTimeout(() => this._mergeNow(), this.windowMs);
      return null;  // 表示已缓冲，稍后返回
    } else {
      // 不可合并，立即执行已有的
      if (this.buffer.length > 0) {
        this._mergeNow();
      }
      return request;  // 返回当前请求直接执行
    }
  }

  /**
   * 判断是否可合并
   */
  _canMerge(newRequest) {
    if (this.buffer.length === 0) return true;
    
    const last = this.buffer[this.buffer.length - 1];
    
    // 简单启发式：检查关键词重叠
    const lastWords = new Set(last.toLowerCase().split(/\s+/));
    const newWords = new Set(newRequest.toLowerCase().split(/\s+/));
    const overlap = [...newWords].filter(w => lastWords.has(w)).length;
    
    // 有重叠或新请求很短（可能是追问）
    return overlap > 0 || newRequest.length < 20;
  }

  /**
   * 立即合并执行
   */
  _mergeNow() {
    if (this.buffer.length === 0) return null;
    
    clearTimeout(this.timer);
    const merged = this.buffer.splice(0, this.maxItems);
    
    // 构建合并后的请求
    if (merged.length === 1) {
      return merged[0];
    }
    
    return `请依次回答以下 ${merged.length} 个相关问题：\n\n${
      merged.map((r, i) => `${i + 1}. ${r}`).join('\n')
    }`;
  }
}

module.exports = { BatchLLM, BatchedQueue, RequestMerger };
```

---

## 使用场景示例

### 场景 1：批量代码审查

```javascript
const { BatchLLM } = require('./batch-llm.js');

const batcher = new BatchLLM({
  model: yourLLMFunction,
  maxBatchSize: 5
});

// 10 个文件，只需 2 次调用
const files = ['auth.ts', 'payment.ts', 'user.ts', ...];
const questions = files.map(f => `审查 ${f} 的安全问题`);

const results = await batcher.batchProcess(questions, {
  outputFormat: 'json'
});
// results[0] = auth.ts 的审查结果
// results[1] = payment.ts 的审查结果
```

### 场景 2：智能客服合并

```javascript
const { RequestMerger } = require('./batch-llm.js');

const merger = new RequestMerger({
  windowMs: 3000,  // 3秒内的问题合并
  onMerged: async (mergedQuestion) => {
    return await model(mergedQuestion);
  }
});

// 用户连续提问
merger.push("北京天气怎么样");      // 缓冲
merger.push("那上海呢");            // 合并
merger.push("广州呢");              // 合并
// 3秒后：一次调用 "北京、上海、广州天气"
```

### 场景 3：后台批量分析

```javascript
const { BatchedQueue } = require('./batch-llm.js');

const queue = new BatchedQueue({
  maxBatchSize: 20,
  maxWaitMs: 10000,  // 10秒一批
  onBatch: async (items) => {
    console.log(`批量处理 ${items.length} 个任务`);
    return await model.batchAnalyze(items);
  }
});

// 模拟大量请求涌入
for (let i = 0; i < 100; i++) {
  queue.add(`分析数据项 #${i}`);
}
// 自动分批：100 / 20 = 5 次调用（原来要 100 次）
```

---

## 节省效果估算

| 场景 | 原调用次数 | 优化后 | 节省比例 |
|------|-----------|--------|---------|
| 审查 10 个文件 | 10 次 | 2 次 | **80%** |
| 连续问 5 个问题 | 5 次 | 1 次 | **80%** |
| 100 条数据分析 | 100 次 | 5 次 | **95%** |
| FAQ 问答（带缓存） | 50 次 | 5 次 | **90%** |

---

## 配置建议

| 参数 | 建议值 | 说明 |
|------|-------|------|
| maxBatchSize | 5-10 | 一批最多几个问题，太多影响质量 |
| maxWaitMs | 3000-5000 | 延迟等待时间，用户体验 vs 成本平衡 |
| outputFormat | 'json' | JSON 比文本更容易解析分割 |

---

## 注意事项

1. **质量问题**：批量过大可能导致回答质量下降，建议每批 ≤ 10 个
2. **超时处理**：批量调用耗时更长，设置合理的超时时间
3. **错误隔离**：一个失败不应影响其他结果，做好异常处理
4. **上下文限制**：确保批量后的总 token 不超出模型限制

---

## 扩展：结合缓存

```javascript
// 批量 + 缓存 = 极致省钱
const cache = new Map();

async function batchWithCache(questions) {
  // 先查缓存
  const cached = questions.filter(q => cache.has(q));
  const uncached = questions.filter(q => !cache.has(q));
  
  // 只调用未缓存的
  const results = await batcher.batchProcess(uncached);
  
  // 存入缓存
  uncached.forEach((q, i) => cache.set(q, results[i]));
  
  // 合并返回
  return questions.map(q => cache.get(q));
}
```

**叠加效果：批量节省 80% + 缓存节省 50% = 总体节省 90%+**

---

**需要我针对你的具体使用场景（如 OpenClaw 的 sessions_spawn）做适配吗？**