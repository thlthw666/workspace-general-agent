# SESSION-STATE.md

## 当前任务
- 为石头哥设计“大同证券 + QMT + 长期开机 Windows + 服务器”的交易数据接入架构。
- 主路线已确定：Windows 本地 QMT worker 主动 push 到服务器，服务器统一入库、去重、选股、MCP。

## 已确认条件
- 券商：大同证券
- 已开通：QMT
- 本地环境：有长期开机 Windows 机器
- 不再以同花顺网页抓取为主线

## 已完成
- 已完成 GitHub 调研并输出飞书文档：同花顺/券商交易数据接入调研
- 已写实现计划：`docs/plans/2026-03-09-datong-qmt-integration.md`
- 已向用户解释核心链路：QMT 不直接给服务器；由 Windows 上的 bridge/worker 从 QMT 读取并通过 HTTPS POST 推送到服务器

## 当前关键结论
- 最稳的传输方式：`QMT -> Windows Python bridge -> HTTPS POST -> 服务器 /ingest`
- v1 先同步四类数据：余额、持仓、当日委托、当日成交
- 历史数据若 QMT 不足，则通过大同证券导出的成交/交割单/流水补历史

## 下一步
1. 给用户输出最小接口定义（payload / /ingest / ACK）或直接给代码骨架
2. 优先实现 Windows worker + 服务器 ingest 最小版
3. 再接 DuckDB/Postgres 与选股逻辑

## 风险/阻塞
- 暂未核实大同 QMT 是否直接暴露完整历史成交与资金流水
- 需后续在 Windows 真机上验证 QMT API 可用性与登录模式要求
