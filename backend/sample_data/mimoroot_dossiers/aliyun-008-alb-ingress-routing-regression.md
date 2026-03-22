# 阿里云入口路由故障：ALB Ingress 规则回归导致灰度流量误切正式环境

## 事件摘要
- 2026-03-14 下午，多个核心接口在灰度发布后出现异常，请求被错误路由到未准备好的新版本服务。
- 用户侧表现为同一会话中接口结果不一致，部分请求返回 404，部分请求命中新旧版本不同逻辑。
- 故障窗口前 10 分钟，平台团队更新了 ACK 集群中的 ALB Ingress 规则与 canary header 条件。

## 影响范围
- 影响登录后交易链路中的灰度用户，也间接影响部分正式用户流量。
- 主要波及 `trade-service-canary`、`user-service` 和 `api-gateway` 的路由稳定性。
- 故障处于 P2 向 P1 演化边缘，因为一旦误切流量比例继续扩大，会直接影响正式链路。

## 时间线
- 14:02 发布新版 Ingress 规则。
- 14:06 第一批 404 与逻辑错乱告警触发。
- 14:08 ARMS 显示请求在 `api-gateway -> trade-service-canary` 路径激增。
- 14:11 值班同学发现 header 匹配条件与旧规则不兼容。
- 14:16 回滚 Ingress 规则后，错误率开始下降。

## 观测信号
- ALB 访问日志显示部分不应命中灰度的请求被转发到 `trade-service-canary`。
- SLS: 404 日志集中出现在 canary 版本尚未暴露的路由前缀。
- ARMS: 业务逻辑耗时正常，但错误集中在错误目标服务返回。
- 应用实例 CPU、内存平稳，说明不是容量问题。

## 近期变更
- 更新了 Ingress canary header 匹配规则。
- 调整了 path rewrite 策略。
- 未发现应用版本大规模切换。

## 系统拓扑
- Client -> `alb-public-entry`
- `alb-public-entry` -> `api-gateway`
- `api-gateway` -> `trade-service`
- `api-gateway` -> `trade-service-canary`
- `api-gateway` -> `user-service`

## 初步判断
- 最可能是 Ingress 路由规则回归，导致流量匹配条件错误。
- 这类问题与业务代码本身无关，更接近入口流量治理配置失真。
- 若不尽快修复，会把更多正式流量导入未完全准备好的灰度版本。

## 已执行动作
- 已回滚 ALB Ingress 规则。
- 暂停继续放量灰度。
- 正在核对 header、cookie 与 path rewrite 的组合规则。
