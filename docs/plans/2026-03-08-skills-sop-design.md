# Skills 安装 SOP 与验收工具设计

**日期**：2026-03-08
**目标**：为当前 Linux/OpenClaw 环境补齐一份可执行的 Skills 安装 SOP，以及两个可复用脚本（安装/同步检查、安装后验收），并据此对已安装技能做一次全量检测。

## 背景
当前工作区已经积累了较多 skills，但安装和验收主要依赖经验，容易出现以下问题：
- 技能目录存在但 OpenClaw 不读取
- 技能目录存在但缺少 `SKILL.md`
- 仓库包装目录混入 skills 根目录，造成嵌套与重复
- 只看“安装成功”输出，没有做结构化验收
- Windows/教程环境的路径与当前 Linux 环境不一致，容易误抄

## 设计目标
本次交付 3 件东西：
1. 一份适配当前环境的《Skills 安装 SOP》
2. 一个“安装/同步检查脚本”
3. 一个“安装后验收脚本”（按 B 标准）

并对当前 `/root/.openclaw/skills` 下已安装技能执行全量检测。

## 交付结构
- SOP 文档：`docs/plans/2026-03-08-skills-install-sop.md`
- 安装/同步检查脚本：`scripts/check_skills_sync.py`
- 安装后验收脚本：`scripts/verify_skills_install.py`
- 检测结果：运行脚本生成终端摘要；必要时可输出 JSON/Markdown 报告

## 脚本职责划分

### 1. check_skills_sync.py
定位为“目录与同步层检查”，关注是否“装到对的地方”。

**检查项：**
- skills 根目录是否存在
- 一级目录数量与列表
- 每个一级目录是否存在根级 `SKILL.md`
- 每个目录内是否存在嵌套 `SKILL.md`
- 是否存在疑似“仓库包装目录”或异常嵌套
- 是否存在软链接（记录但不直接判错）
- 是否存在目录名重复的语义风险（规范化后冲突）

**输出分级：**
- PASS：结构正常
- WARN：存在嵌套 `SKILL.md`、仓库包装、软链接等需人工关注项
- FAIL：缺少根级 `SKILL.md`、目录不可读等

### 2. verify_skills_install.py
定位为“B 标准验收”，关注是否“装完后合格”。

**检查项：**
- 目录存在
- 根级 `SKILL.md` 存在且非空
- frontmatter 是否存在（若缺失，记 WARN）
- `description` 是否存在（frontmatter 或正文前段）
- 标题是否存在
- 相对路径引用是否指向存在文件（仅检查常见 markdown 链接）
- 是否存在明显重复/嵌套风险

**输出分级：**
- PASS：满足基础结构 + 元数据要求
- WARN：可用但不规范（如无 frontmatter、有多份嵌套 `SKILL.md`）
- FAIL：缺少根级 `SKILL.md`、空文件、关键元数据缺失严重

## 非目标
- 本次不做需要外部凭据/授权的 smoke test
- 不自动修改第三方 skill 内容
- 不直接重启 gateway

## 关键决策
- 以 `/root/.openclaw/skills` 为唯一技能读取根目录
- “根级 `SKILL.md`” 是本次最重要验收条件
- 对于像 `planning-with-files-repo`、`superpowers` 这类存在嵌套技能的目录，默认记 WARN 而不是 FAIL
- 输出要兼顾机器可读（JSON）和人类可读（plain summary）

## 风险与失效条件
- 某些 skill 并非标准单目录结构，可能带来误报 WARN
- 若技能生态允许非 `SKILL.md` 入口，本次脚本会偏保守
- 如后续用户要求真实可执行测试，需要升级为 C 标准并补最小 smoke test 能力

## 执行顺序
1. 写 SOP 文档
2. 写 `check_skills_sync.py`
3. 写 `verify_skills_install.py`
4. 跑全量检测
5. 汇总结果并给出建议
