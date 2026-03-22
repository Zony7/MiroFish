# 阿里云电商订单链路故障：Redis 超时导致下单 5xx 激增

## 事件摘要
- 2026-03-18 10:20 之后，`order-service` 在华东 1 主链路出现 5xx 激增，请求成功率从 99.92% 降到 91.3%。
- 用户主要反馈为“提交订单失败”与“购物车结算卡死”，峰值期间每分钟失败订单约 2800 单。
- 订单链路在 10:21 有一次由 `release-bot` 发起的配置变更，目标为 Redis 连接超时参数。

## 影响范围
- 核心交易链路受到影响，首页浏览和商品详情基本正常，但提交订单、优惠券锁定和库存冻结部分失败。
- 影响地域集中在华东 1，可用区 A/B 均有报错，整体属于核心链路 P1 风险事件。
- 下游 `inventory-service` 与 `promotion-service` 呈现被动超时，属于连带症状。

## 时间线
- 10:17 `order-service` 平均 RT 从 120ms 抬升到 260ms。
- 10:21 配置中心发布 `redis.pool.read_timeout` 变更，参数从 `200ms` 改成 `20ms`。
- 10:23 CloudMonitor 触发 `order-service 5xx ratio > 8%` 告警。
- 10:24 ARMS trace 显示 `order-service -> redis-order-cache` 的 timeout rate 抬升到 18%。
- 10:27 `inventory-service` 出现线程池堆积，但 Redis 资源本身 CPU 与内存并未打满。
- 10:31 业务值班同学手动回滚配置后，错误率开始下降。

## 观测信号
- CloudMonitor: `order-service` 5xx ratio 峰值 14.7%，QPS 未出现异常突增。
- ARMS: `GetOrderContext` trace group p95 从 85ms 升到 640ms，timeout_rate 18%。
- SLS: 日志中高频出现 `RedisTimeoutException: command timed out after 20ms`。
- `promotion-service` 和 `inventory-service` 的错误基本都出现在等待订单上下文阶段，说明可能是共享依赖上游症状。
- Redis 实例 `redis-order-cache` 连接数略升，但 CPU 维持 33%，慢查询指标无明显异常。

## 近期变更
- 10:21 由 `release-bot` 发布订单链路配置。
- 变更内容为 `redis.pool.read_timeout=20ms`，变更说明中提到“缩短读超时以避免连接堆积”。
- 过去 24 小时内未发现 `redis-order-cache` 扩缩容、切主或网络变更。

## 系统拓扑
- `api-gateway` -> `order-service` -> `redis-order-cache`
- `order-service` -> `inventory-service`
- `order-service` -> `promotion-service`
- `order-service` 同时依赖 `rds-order-primary` 写单，但 RDS 指标平稳。

## 初步判断
- 最可疑的是近期配置变更将 Redis 读超时缩得过小，导致正常抖动被误判成超时。
- Redis 资源本身没有明显容量瓶颈，更像是应用侧参数回归，而不是基础设施真实故障。
- 若不及时回滚，可能触发上游重试放大，进一步放大 `inventory-service` 和 `promotion-service` 的延迟。

## 已执行动作
- 10:31 已回滚配置到 `200ms`。
- 10:33 订单入口开启 15% 降级，减少非核心流量。
- 10:36 观察到 5xx ratio 回落到 4% 以下，但仍需确认是否存在残余连接抖动。
