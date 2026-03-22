# 阿里云 ACK 集群故障：CoreDNS 解析退化导致服务间调用超时

## 事件摘要
- 2026-03-09 上午，ACK 集群内多个核心服务出现间歇性超时，最早由 `user-service` 与 `order-service` 观测到。
- 故障表现为 Pod 内部服务名解析延迟明显增加，部分请求直接报 `i/o timeout` 或 `no such host`。
- 事故发生前 15 分钟，平台团队对 `coredns` 做过一次镜像滚动升级。

## 影响范围
- 登录、下单、用户信息查询均有波动，核心链路间歇失败。
- 故障以 ACK 内网流量为主，公网入口 `api-gateway` 自身健康。
- 当前属于 P1 风险，若 DNS 解析持续抖动会演化为多服务雪崩。

## 时间线
- 09:05 平台团队开始升级 `coredns` deployment。
- 09:12 第一批 Pod 重建完成。
- 09:16 `user-service` 日志出现零星 `lookup profile-service on 100.100.2.136:53: i/o timeout`。
- 09:19 `order-service` p95 从 110ms 升到 890ms。
- 09:21 CloudMonitor 告警：`order-service timeout ratio > 6%`。
- 09:28 暂停 CoreDNS 升级并回滚副本配置，解析成功率开始恢复。

## 观测信号
- SLS: 高频报错 `dial tcp: lookup profile-service: no such host`。
- ARMS: 多个 trace group 在服务发现阶段耗时异常，业务逻辑本身执行时间无明显变化。
- ACK 监控显示 `coredns` Pod CPU 峰值 87%，并伴随 request latency 抖动。
- 业务服务的下游目标分散，不像单一 Redis / RDS 故障，更像统一的服务发现层问题。

## 近期变更
- 09:05 `coredns` 镜像版本从 `1.10.1` 升级到 `1.11.0`。
- 同时调整了 `forward` 插件配置，将上游解析并发数从默认值改成更激进的限制。
- 过去 2 小时内没有业务服务大规模发布。

## 系统拓扑
- `api-gateway` -> `user-service`
- `api-gateway` -> `order-service`
- `order-service` -> `profile-service`
- `order-service` -> `inventory-service`
- ACK 集群内所有服务发现均依赖 `coredns.kube-system.svc.cluster.local`

## 初步判断
- 高概率是 CoreDNS 升级或配置调整引入了解析退化。
- 问题不太像单个业务服务发布回归，因为受影响服务广且错误点集中在 name resolution。
- 若继续滚动升级，问题可能进一步扩大到更多 namespace。

## 已执行动作
- 暂停 CoreDNS 升级。
- 回滚配置并将副本数从 2 提升到 4。
- 对核心服务下发临时直连配置作为应急兜底。
