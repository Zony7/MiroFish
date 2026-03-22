# 阿里云异步链路故障：RocketMQ 消费积压引发订单状态回压

## 事件摘要
- 2026-03-11 下午，订单创建成功后状态迟迟不更新，用户大量反馈“已支付但订单仍显示待确认”。
- 故障主因疑似出现在 `rocketmq-order-events` 消费链路，`notify-worker` 与 `fulfillment-worker` 处理明显落后。
- 入口下单链路一度仍可用，但异步积压开始反向放大同步查询压力。

## 影响范围
- 影响订单状态刷新、发货通知、优惠券核销确认等异步流程。
- 用户会频繁重复查询订单状态，间接抬高 `order-service` 与 `payment-service` 的读压力。
- 当前属于 P2 向 P1 演化风险，如果 backlog 继续增长，可能波及主交易链路。

## 时间线
- 15:02 上线 `notify-worker` 新版本，增加消息幂等检查逻辑。
- 15:11 RocketMQ backlog 开始持续增长。
- 15:18 `notify-worker` 消费延迟超过 9 分钟。
- 15:22 CloudMonitor 告警：`rocketmq-order-events consumer lag > threshold`。
- 15:25 用户侧订单状态查询 QPS 提升 3.4 倍。
- 15:31 回滚 `notify-worker` 后，新消息消费速度恢复，但历史 backlog 仍需清理。

## 观测信号
- CloudMonitor: topic backlog 从 2 万条增长到 48 万条。
- SLS: `notify-worker` 高频日志 `idempotency check timeout, retry later`。
- ARMS: `notify-worker` 中访问 `coupon-service` 的子调用超时增加，但并非所有消息都失败。
- `order-service` 同期查询流量显著上升，属于异步异常引发的回压副作用。

## 近期变更
- 15:02 发布 `notify-worker` 新版本。
- 新版本引入一次外部幂等查询，并将失败重试从 1 次提高到 5 次。
- RocketMQ 集群本身没有扩缩容或 broker 故障记录。

## 系统拓扑
- `order-service` -> `rocketmq-order-events`
- `rocketmq-order-events` -> `notify-worker`
- `rocketmq-order-events` -> `fulfillment-worker`
- `notify-worker` -> `coupon-service`
- `order-service` <- Client 订单状态轮询

## 初步判断
- 最可能原因是新版本 `notify-worker` 逻辑增加了外部调用并放大重试，导致消费能力下降。
- 积压本身又诱发用户重复查询，形成同步链路回压。
- 如果不尽快削峰和清 backlog，故障会继续向入口链路传播。

## 已执行动作
- 已回滚 `notify-worker` 新版本。
- 暂时关闭高频状态轮询接口的部分非必要字段。
- 正在执行 backlog 分段清理，并准备补偿任务。
