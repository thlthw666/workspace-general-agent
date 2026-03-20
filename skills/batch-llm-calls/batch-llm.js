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
    this.windowMs = options.windowMs || 3000;
    this.maxItems = options.maxItems || 5;
    this.buffer = [];
    this.timer = null;
    this.onMerged = options.onMerged;
  }

  push(request) {
    if (this._canMerge(request)) {
      this.buffer.push(request);
      
      if (this.buffer.length >= this.maxItems) {
        return this._mergeNow();
      }
      
      clearTimeout(this.timer);
      this.timer = setTimeout(() => this._mergeNow(), this.windowMs);
      return null;
    } else {
      if (this.buffer.length > 0) {
        this._mergeNow();
      }
      return request;
    }
  }

  _canMerge(newRequest) {
    if (this.buffer.length === 0) return true;
    
    const last = this.buffer[this.buffer.length - 1];
    const lastWords = new Set(last.toLowerCase().split(/\s+/));
    const newWords = new Set(newRequest.toLowerCase().split(/\s+/));
    const overlap = [...newWords].filter(w => lastWords.has(w)).length;
    
    return overlap > 0 || newRequest.length < 20;
  }

  _mergeNow() {
    if (this.buffer.length === 0) return null;
    
    clearTimeout(this.timer);
    const merged = this.buffer.splice(0, this.maxItems);
    
    if (merged.length === 1) {
      return merged[0];
    }
    
    return `请依次回答以下 ${merged.length} 个相关问题：\n\n${
      merged.map((r, i) => `${i + 1}. ${r}`).join('\n')
    }`;
  }
}

// OpenClaw 集成示例
async function batchSpawnCalls(tasks, options = {}) {
  const batcher = new BatchLLM({
    maxBatchSize: options.maxBatchSize || 5
  });

  // 将多个 sessions_spawn 合并为一次调用
  const combinedTask = `请依次完成以下 ${tasks.length} 个任务：

${tasks.map((t, i) => `任务${i + 1}: ${t}`).join('\n\n')}

要求：
1. 每个任务独立回答
2. 用 "---TASK_SEPARATOR---" 分隔不同任务的结果
3. 保持任务顺序`;

  return combinedTask;
}

module.exports = { 
  BatchLLM, 
  BatchedQueue, 
  RequestMerger,
  batchSpawnCalls
};