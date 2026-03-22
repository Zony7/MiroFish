# 阿里云支付链路故障：RDS 连接耗尽导致支付确认超时

## 事件摘要
- 2026-03-12 晚间大促预热期间，`payment-service` 出现大面积支付确认超时，用户表现为“支付中”长时间不返回。
- 22:05 至 22:18，支付确认成功率从 99.7% 降到 86.4%，退款查询与账单对账接口也同步变慢。
- 当前材料显示支付入口流量提升明显，同时 `rds-payment-primary` 连接数接近上限。

## 影响范围
- 受影响业务包括支付确认、支付状态查询和部分退款单状态同步。
- 故障主要集中在华南 1 主 Region，跨区容灾链路未自动接管。
- 该故障直接影响收入转化，严重度至少为 P1。

## 时间线
- 21:55 预热活动开始，入口流量逐步拉高。
- 22:02 `payment-service` 平均 RT 从 180ms 升到 410ms。
- 22:05 CloudMonitor 触发 `DBConnections usage > 90%` 告警。
- 22:07 ARMS trace 显示 `ConfirmPayment` 调用中大量请求阻塞在数据库连接获取阶段。
- 22:10 SLS 日志出现 `Too many connections` 与 `Acquire connection timeout`。
- 22:14 DBA 临时提升连接上限，同时业务侧开启支付查询缓存。

## 观测信号
- CloudMonitor: `rds-payment-primary` 当前连接数 1930 / max 2000，活跃会话数峰值 1780。
- CloudMonitor: `payment-service` 节点 CPU 仅 48%，说明瓶颈不在应用实例本身。
- ARMS: `ConfirmPayment` p95=2.9s，数据库子调用占比 81%。
- SLS: 高频日志 `HikariPool-1 - Connection is not available, request timed out after 30000ms`。
- 历史故障中曾出现类似“促销流量 + 连接池配置偏小 + 慢 SQL”组合问题。

## 近期变更
- 当日 20:30 有一次支付路由规则调整，将更多查询请求并入主库读路径。
- 20:45 对账任务窗口从凌晨提前到晚高峰前半小时。
- 未发现数据库主备切换与网络抖动记录。

## 系统拓扑
- `api-gateway` -> `payment-service`
- `payment-service` -> `rds-payment-primary`
- `payment-service` -> `redis-payment-cache`
- `payment-service` -> `billing-service`
- `billing-service` 同样依赖 `rds-payment-primary` 的部分共享表。

## 初步判断
- 最可能原因是主库连接数耗尽，且高峰流量下查询请求与写请求竞争连接池。
- 次要风险是对账任务提前执行与路由规则调整叠加，放大了主库压力。
- 若不限制非核心查询流量，30 分钟内可能扩散到退款、账单与风控链路。

## 已执行动作
- DBA 临时将最大连接数提高 20%。
- 业务侧开启支付结果缓存，并对账单查询接口进行限流。
- 正在排查是否存在慢 SQL 与连接泄漏。
