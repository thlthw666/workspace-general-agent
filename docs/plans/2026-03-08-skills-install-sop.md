# Skills 安装 SOP（适配当前 Linux / OpenClaw 环境）

适用环境：当前主机以 `/root/.openclaw/skills` 为唯一技能根目录。

## 目标
把 Skills 安装从“个人经验”变成“稳定流程”。

## 0. 安装前检查
先确认 4 件事：
1. OpenClaw 工作是否正常
   - `openclaw status`
   - `openclaw gateway health`
2. ClawHub 身份是否正常
   - `npx clawhub@latest whoami`
3. 技能来源属于哪一类
   - ClawHub 注册表技能
   - GitHub 直装技能（仓库内必须有 `SKILL.md`）
4. 最终技能目录必须是：
   - `/root/.openclaw/skills`

## 1. 注册表技能安装流程
```bash
npx clawhub@latest login
npx clawhub@latest whoami
npx clawhub@latest install <slug> --dir /root/.openclaw/skills
```

安装后立即检查：
```bash
python3 scripts/check_skills_sync.py --skills-dir /root/.openclaw/skills
python3 scripts/verify_skills_install.py --skills-dir /root/.openclaw/skills
```

## 2. GitHub 直装流程
前提：仓库内必须存在 `SKILL.md`。

```bash
git clone --depth 1 <repo-url> /tmp/<skill-name>
find /tmp/<skill-name> -name SKILL.md
```

若根目录就是技能：
```bash
cp -R /tmp/<skill-name> /root/.openclaw/skills/<skill-name>
```

若技能在子目录：
- 只同步真正的技能目录到 `/root/.openclaw/skills/<skill-name>`
- 不要把整个仓库包装层直接塞进 skills 根目录

安装后同样执行：
```bash
python3 scripts/check_skills_sync.py --skills-dir /root/.openclaw/skills
python3 scripts/verify_skills_install.py --skills-dir /root/.openclaw/skills
```

## 3. 验收标准（当前采用 B 标准）
### A. 目录/同步层
- 技能目录存在
- 根级 `SKILL.md` 存在
- 无明显错误嵌套

### B. 安装后验收层
- `SKILL.md` 非空
- Markdown 标题存在
- description 存在（frontmatter 或正文简介）
- 相对路径引用基本有效
- 无明显重复/异常包装

## 4. 常见错误与处理
### 错误 1：明明装了但没生效
先查：是不是没落到 `/root/.openclaw/skills`

### 错误 2：目录里有文件，但没有根级 `SKILL.md`
说明装进去的可能是仓库包装层，不是真正技能根目录。

### 错误 3：注册表找不到技能
改走 GitHub 直装，但必须先确认仓库里有 `SKILL.md`。

### 错误 4：装完想直接 `gateway restart`
当前机器上 `systemd --user` 不稳定，不能把 restart 当唯一验证手段。优先做：
- 目录检查
- 验收脚本检查
- 必要时再做真实调用验证

## 5. 推荐日常命令
### 看目录同步状态
```bash
python3 scripts/check_skills_sync.py --skills-dir /root/.openclaw/skills
```

### 看安装验收结果
```bash
python3 scripts/verify_skills_install.py --skills-dir /root/.openclaw/skills
```

### 输出 JSON 报告
```bash
python3 scripts/check_skills_sync.py --skills-dir /root/.openclaw/skills --json-out tmp/check-skills-sync.json
python3 scripts/verify_skills_install.py --skills-dir /root/.openclaw/skills --json-out tmp/verify-skills-install.json
```

## 6. 当前原则
- 先确认身份
- 再确认来源
- 再确认路径
- 最后做验收

记住一句话：
**安装成功不等于生效，生效也不等于合格。**
