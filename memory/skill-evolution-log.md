tags: [memory, lifecycle:P0]
lifecycle: P0


## [2026-05-01 07:22] dogfood

**触发原因**：微信文章直接用 browser 而非 wechat-reader
**更新类型**：add_anti_pattern
**建议内容**：

### ❌ 微信文章直接用 browser 而非 wechat-reader

**失败场景**：
**失败场景**：
用户要求阅读微信文章时，直接调用 browser 工具而非专用的 wechat-reader 技能。

**根因**：
- 没有执行"资产优先"检查
- URL 模式匹配未触发技能推荐
- 规则在文件里但未被执行

**正确做法**：
1. 任务执行前先调用 `rule_enf...

---

## [2026-05-01 07:22] wechat-reader

**触发原因**：微信文章直接用 browser 而非 wechat-reader
**更新类型**：add_anti_pattern
**建议内容**：

### ❌ 微信文章直接用 browser 而非 wechat-reader

**失败场景**：
**失败场景**：
用户要求阅读微信文章时，直接调用 browser 工具而非专用的 wechat-reader 技能。

**根因**：
- 没有执行"资产优先"检查
- URL 模式匹配未触发技能推荐
- 规则在文件里但未被执行

**正确做法**：
1. 任务执行前先调用 `rule_enf...

---

## [2026-05-01 07:22] llm-wiki-full

**触发原因**：微信文章直接用 browser 而非 wechat-reader
**更新类型**：add_anti_pattern
**建议内容**：

### ❌ 微信文章直接用 browser 而非 wechat-reader

**失败场景**：
**失败场景**：
用户要求阅读微信文章时，直接调用 browser 工具而非专用的 wechat-reader 技能。

**根因**：
- 没有执行"资产优先"检查
- URL 模式匹配未触发技能推荐
- 规则在文件里但未被执行

**正确做法**：
1. 任务执行前先调用 `rule_enf...

---
