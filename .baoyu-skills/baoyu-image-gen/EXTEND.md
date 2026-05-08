---
version: 1
default_provider: openai
default_quality: 2k
default_aspect_ratio: null
default_image_size: null
default_model:
  google: null
  openai: gemini-3-pro-image-preview
  openrouter: null
  dashscope: null
  replicate: null
batch:
  max_workers: 3
  provider_limits:
    openai:
      concurrency: 2
      start_interval_ms: 1500
---

# 自定义配置说明

## 石头哥自定义模型配置

使用自建 OpenAI 兼容 API：
- API Base URL: https://ai98.vip/v1
- Model: gemini-3-pro-image-preview
- 接口模式: chat completions（OPENAI_IMAGE_USE_CHAT=true）

## 环境变量

需在调用前设置：
```bash
export OPENAI_BASE_URL="https://ai98.vip/v1"
export OPENAI_API_KEY="sk-emI8MrlTg3WReTiMD6205a81Be4645De81859776495a5820"
export OPENAI_IMAGE_MODEL="gemini-3-pro-image-preview"
export OPENAI_IMAGE_USE_CHAT="true"
```

## 人物生成默认规则

- 生成包含人物的图片时，除非用户明确指定，默认生成**中国人外貌**（东亚面孔特征）
- 适用于所有风格：摄影、插画、写实、艺术风格等
- 提示词中加入："Chinese person, East Asian features, Chinese appearance"
