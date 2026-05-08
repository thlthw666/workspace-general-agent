## R-2026-04-11-05 网关生存第一原则 (Gateway Survival First)
- **规则**：网关是生命线，任何可能影响网关的操作（模型配置、cron 修改、重启）必须：
  1. 先在测试环境验证
  2. 确保 systemd 服务正常或有可靠的守护进程
  3. 重启前必须确认当前网关 PID 和启动方式
  4. 重启后必须验证新 PID 和服务状态
  5. **禁止在凌晨 cron 高峰期（03:00-04:00）做任何网关操作**
- **原因**：网关挂了 = 所有代理失联 = 用户完全失控 = 最高优先级故障
- **触发事件**：2026-04-11 凌晨 03:34/03:43/03:49 三次网关崩溃，导致所有代理失联
- **验证方式**：
  ```bash
  # 重启前
  ps aux | grep openclaw-gateway
  systemctl --user status openclaw-gateway.service
  
  # 重启后
  ps aux | grep openclaw-gateway  # 验证新 PID
  openclaw gateway status         # 验证服务状态
  curl -s http://127.0.0.1:18789/health  # 验证接口可达
  ```

## R-2026-04-11-06 systemd 服务强制保活 (Systemd Service Mandatory)
- **规则**：网关必须由 systemd 托管，配置 `Restart=always` + `RestartSec=10s`，禁止长期依赖前台进程
- **原因**：前台进程无保护，terminal 断开/SSH 断线/意外 kill 都会导致网关死亡
- **触发事件**：2026-04-11 网关运行在前台进程（PID 2024958），无 systemd 保护
- **临时方案**：当 systemd 不可用时，必须部署 watchdog 守护进程（如 `/tmp/openclaw-gateway-watchdog.sh`）
- **修复路径**：
  ```bash
  openclaw doctor --repair  # 修复 systemd 配置
  systemctl --user enable openclaw-gateway.service
  systemctl --user start openclaw-gateway.service
  ```

## R-2026-04-11-07 配置变更必须验证运行态 (Config Change Must Verify Runtime)
- **规则**：任何配置变更（provider、模型、alias）后，必须验证运行态，不能只看配置文件
- **原因**：配置写入成功 ≠ 运行态生效，网关缓存可能导致配置不生效
- **触发事件**：2026-04-11 13:52 lemonapi provider 配置写入成功，但 `/models` 列表不显示
- **验证方式**：
  ```bash
  openclaw gateway restart  # 重启网关刷新缓存
  openclaw models status    # 验证模型列表
  /models                   # 验证 provider 列表
  ```

## R-2026-04-11-08 后台命令必须二次验证 (Background Command Must Double-Check)
- **规则**：后台命令（如 `openclaw gateway restart`）不能只看 tool result，必须用独立命令二次验证
- **原因**：后台命令返回时机不确定，`missing tool result` 不等于操作失败
- **触发事件**：2026-04-11 12:19-12:35 多次误判后台命令失败，导致等待用户催促
- **验证方式**：
  ```bash
  # 执行后台命令后，等待 5-10 秒，然后用独立命令验证
  ps aux | grep openclaw-gateway  # 验证进程状态
  openclaw gateway status         # 验证服务状态
  curl -s http://127.0.0.1:18789/health  # 验证接口可达
  ```

## R-2026-04-11-09 关键 Provider 必须配置主备地址 (Critical Provider Must Have Fallback)
- **规则**：关键 provider（如 ai98、ccvibe）必须配置主备地址，确保高可用
- **原因**：单一地址故障会导致模型完全不可用
- **触发事件**：2026-04-11 12:19 从 ai98.vip 切到 api.smallai.asia 后，curl 超时导致模型不可用
- **配置方式**：
  ```json
  {
    "baseURL": "https://ai98.vip/v1",
    "fallback": {
      "baseURL": "https://api.smallai.asia/v1"
    }
  }
  ```
- **验证方式**：
  ```bash
  # 测试主地址
  curl -s -m 10 "https://ai98.vip/v1/models" -H "Authorization: Bearer $API_KEY"
  
  # 测试备用地址
  curl -s -m 10 "https://api.smallai.asia/v1/models" -H "Authorization: Bearer $API_KEY"
  ```

## R-FIX-2026-04-12-90272dda timeout
- **优先级**: P0 | **出现**: 69次 | **跨代理**: 否
- **规则**: 超时操作使用 yieldMs 延长等待，或拆分为更小任务；单任务超时上限60s
- **影响**: general-agent
- **来源**: FIX Engine 自动生成 2026-04-11T19:00:46Z

## R-FIX-2026-04-30-24a6a235 routing_error
- **优先级**: P1 | **出现**: 2次 | **跨代理**: 否
- **规则**: Feishu routing 匹配失败时，检查根级 bindings[]，不依赖默认 agent 兜底
- **影响**: general-agent
- **来源**: FIX Engine 自动生成 2026-04-30T01:06:46Z

## R-FIX-2026-05-01-24a6a235 routing_error
- **优先级**: P0 | **出现**: 3次 | **跨代理**: 否
- **规则**: Feishu routing 匹配失败时，检查根级 bindings[]，不依赖默认 agent 兜底
- **影响**: general-agent
- **来源**: FIX Engine 自动生成 2026-04-30T22:51:46Z

## R-2026-05-01-10 批量文件操作必须分批+限流 (Batch File Operations Must Be Chunked)
- **规则**: 批量文件操作(读取/扫描/分析)必须:
  1. **分批处理**: 每批≤20个文件
  2. **限流**: 批次间间隔≥2秒
  3. **上下文监控**: 每批后检查context使用率,超70%立即停止
  4. **spawn子代理**: 预计处理>50个文件时,必须spawn子代理,不在主会话执行
  5. **禁止全量加载**: 禁止一次性读取所有文件到上下文
- **原因**: 2026-05-01 07:39-07:45 技能清理任务触发大规模文件读取(511个SKILL.md),导致上下文在6分钟内从正常爆满到1M/1M tokens(100%),主会话完全卡死
- **触发事件**: 石头哥发起"结合技能图谱开始进化"任务,涉及168个技能扫描
- **后果**: 
  - 主会话死循环(每次对话追加memory history → 上下文越来越满 → 继续读history → 越读越胀)
  - 无法接收任何新输入
  - 系统强制中断
  - Gateway负载飙升(18.8% CPU / 48.9% 内存)
- **验证方式**:
  ```bash
  # 执行前预估
  find /path/to/files -name "*.md" | wc -l  # 文件总数
  
  # 执行中监控
  session_status  # 每批后检查context使用率
  
  # 超限处理
  if context > 70%:
    spawn子代理继续处理
    主会话立即停止
  ```
- **适用场景**: 技能扫描、日志分析、文档批量处理、代码审查等所有批量文件操作

## R-2026-05-01-11 上下文硬上限与意图摘要 (Context Hard Limit with Intent Summary)
- **触发条件**: Context 使用率 > 85%
- **规则**: 立即停止执行，不等自然溢出
- **动作**:
  1. **停止执行**: 不要再接收新输入
  2. **写入 working-buffer.md**:
     - 已完成的工作摘要（不是完整历史）
     - 下一步计划
     - 阻塞原因（什么导致接近上限）
     - 关键实体/ID/路径（最小必要信息）
  3. **意图摘要代替历史**: 写入记忆的是"意图摘要"，不是"完整历史"
- **原因**: 
  - 压缩只压中间轮次，头尾不动
  - 当任务触发大量记忆读取时，压缩追不上膨胀
  - 85%是安全边界，100%是死循环
- **触发事件**: 2026-05-01 技能清理任务导致上下文爆满(1M tokens/100%)
- **enhanced方案**:
  - 中断后重启，只读working-buffer.md摘要，不重复读历史
  - 避免"中断→重读历史→再次爆满"死循环
- **验证方式**:
  ```bash
  # 每轮结束前检查
  session_status
  # 如果 > 85%:
  #   1. 停止接收新输入
  #   2. 写入 working-buffer.md
  #   3. 回复 HEARTBEAT_OK
  ```
- **跨代理共享**: 所有六代理(general/trend/stock/writer/cognitive/tech-explorer)都必须实现

## R-2026-05-02-12 简约执行原则 (Simplicity First)
- **规则**: 
  1. **第一次就选对方案**: 不要层层 fallback，不要过度设计
  2. **没被要求的不做**: 不要顺手优化其他不相关的东西
  3. **精确编辑**: 改配置只改要求的，不要顺手改其他
  4. **目标驱动**: 给验收标准，不给步骤
- **原因**: AI 太能干了，但不知道什么时候该收手
- **触发事件**: 2026-05-02 学习 CLAUDE.md（GitHub Trending 第一，85.2k 星）
- **核心启发**: 不是工具不够强，是协作方式需要优化。给 AI 清晰的目标，比给详细的步骤更有效。
- **验证方式**:
  - 执行前问自己：这是用户要求的吗？
  - 执行中问自己：这是最简单的方案吗？
  - 执行后问自己：我做了多余的事吗？
