# Working Buffer

## 2026-03-09 09:04 CST
- 用户近期核心主题：如何利用自己交易数据选股，重点是同花顺/券商/QMT 数据接入，不重复造轮子。
- 已完成：GitHub 调研，结论是不以网页抓取为主，优先 QMT/miniqmt、easytrader，服务器只接统一数据层。
- 用户最新确认：大同证券、已开通 QMT、有长期开机 Windows。
- 当前明确架构：Windows 本地 QMT worker 主动 push 到服务器；服务器负责 ingest、去重、入库、选股、MCP。
- 我最新回复核心：QMT 不直接给我；QMT 给 Windows worker；Windows worker 再通过 HTTPS POST 把标准化 JSON 推给服务器。
- 下一步待办：给出最小接口定义或最小代码骨架，先实现余额/持仓/当日委托/当日成交四类数据同步。
