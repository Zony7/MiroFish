# 阿里云入口链路故障：SLB 健康检查抖动导致 API Gateway 频繁摘除后端

## 事件摘要
- 2026-03-15 中午，`api-gateway` 出现请求失败率抬升，客户端侧主要表现为 502/504。
- 入口层流量正常，但 SLB 后端实例在 12:06 至 12:18 间被频繁摘除和恢复。
- 运维记录显示当日上午刚调整过健康检查 URI 与超时时间。

## 影响范围
- 影响对象为所有经过统一入口 `api-gateway` 的业务接口，登录、搜索、下单均有波动。
- 用户侧报错集中在短时尖峰，不是完全不可用，但对体验冲击大。
- 严重度判断为 P1 边缘，若继续抖动会迅速扩展成全站入口故障。

## 时间线
- 11:48 调整 SLB 健康检查 URI，从 `/health` 改为 `/healthz/detail`。
- 11:49 将健康检查超时从 `5s` 缩短为 `1s`。
- 12:06 第一波 502/504 报警触发。
- 12:08 CloudMonitor 显示后端健康实例数在 18 和 6 之间来回波动。
- 12:11 应用节点 CPU 升高但仍未到满载，Nginx worker 连接数有抖动。
- 12:18 回滚 SLB 健康检查配置后，错误率明显回落。

## 观测信号
- CloudMonitor: SLB healthy host count 波动剧烈。
- SLS: `api-gateway` Nginx error log 出现 `upstream prematurely closed connection`。
- ARMS: 业务后端 trace 基本完整，说明请求有相当一部分在入口层被丢弃。
- 后端 ECS 节点健康页正常返回 `/health`，但 `/healthz/detail` 依赖了下游配置中心，偶尔超过 1 秒。

## 近期变更
- 上午由平台团队统一调整健康检查策略，试图提高故障摘除速度。
- 同时开启了更严格的 1 秒超时阈值。
- 未发现 `api-gateway` 版本升级。

## 系统拓扑
- Client -> `slb-public-entry` -> `api-gateway`
- `api-gateway` -> `order-service`
- `api-gateway` -> `search-service`
- `api-gateway` -> `user-service`

## 初步判断
- 入口层真实问题更像健康检查策略回归，而不是后端实例大面积失效。
- 健康检查 URI 依赖下游服务，使检查链路比真实存活性探测更脆弱。
- 若不回滚，SLB 会不断摘除本来健康的实例，制造自激式故障。

## 已执行动作
- 已回滚健康检查 URI 和超时参数。
- 暂时锁定平台变更窗口。
- 正在评估是否将详细健康检查与存活探测分离。
