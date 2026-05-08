# Procedural Memory - 程序性记忆

## 任务执行 SOP

### 微信公众号文章处理
- **触发条件**: 用户提供 `mp.weixin.qq.com` 链接
- **强制流程**:
  1. 先执行 `skill_search "微信公众号"`
  2. 读取 `~/.openclaw/skills/wechat-reader/SKILL.md`
  3. 执行 `node /root/.openclaw/skills/wechat-reader/main.js read "<URL>"`
  4. 如果失败，再考虑 browser 或 web_fetch
- **禁止**: 直接用 web_fetch 或 browser 作为第一选择

### 资产优先原则（2026-04-30 强化）
- **任何任务执行前**，必须先问自己：
  1. 有没有现成 Skill？
  2. 有没有 API/CLI？
  3. 社区有没有人做过？
- **执行顺序**: Skill > API > 脚本 > 浏览器自动化
- **违反后果**: 浪费工具调用次数，降低效率，违背 SOUL.md 承诺

## 最后更新
- 2026-04-30: 新增微信文章处理 SOP（基于用户纠正）
