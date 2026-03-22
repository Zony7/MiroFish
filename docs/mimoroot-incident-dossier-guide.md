# MimoRoot Incident Dossier Guide

## 定位

`Incident Dossier` 是 MimoRoot 第一阶段最重要的输入形式。  
它不是原始监控 dump，也不是一份随手写的复盘，而是把故障材料整理成一份适合 AI 诊断链消费的结构化 Markdown。

当前建议优先把这些材料整理成 dossier：

- 历史故障复盘
- 值班群结论整理
- 告警摘要
- 变更记录摘要
- 关键日志摘录
- 关键 trace / metric 观察结论

## 为什么先用文本

在故障诊断场景里，第一阶段最重要的是把“人类已经知道的故障上下文”结构化：

- 哪条链路坏了
- 影响到谁
- 什么时间开始
- 最近改了什么
- 有哪些观测信号
- 现在最像哪类根因

这些信息本来就大量存在于文本里。  
所以 MimoRoot 第一阶段走 `text-first` 是更合理的路径：

```mermaid
flowchart LR
    A["复盘 / 告警摘要 / 值班结论 / 日志摘录"] --> B["Incident Dossier"]
    B --> C["故障域 Ontology"]
    C --> D["图谱 / Evidence"]
    D --> E["Severity + Root Cause Ranking"]
    E --> F["Diagnosis Report"]
```

## 推荐结构

建议每份 dossier 都至少包含以下章节：

1. `事件摘要`
2. `影响范围`
3. `时间线`
4. `观测信号`
5. `近期变更`
6. `系统拓扑`
7. `初步判断`
8. `已执行动作`

不是每一项都必须完全精确，但缺这些字段会明显降低诊断质量。

## 模板

下面是推荐模板，你也可以直接参考 [mimoroot-incident-dossier-template.md](/Users/zonyyueli/MiroFish/docs/mimoroot-incident-dossier-template.md)：

```md
# 故障标题

## 事件摘要
- 发生了什么
- 哪个服务/资源受影响
- 当前最核心的业务症状

## 影响范围
- 哪些用户 / 地域 / 核心链路受影响
- 当前判断的严重度

## 时间线
- 10:01 某个信号出现
- 10:05 某次变更发布
- 10:08 告警触发

## 观测信号
- 指标
- 日志
- trace

## 近期变更
- 发布
- 配置调整
- 权限/网络/资源策略变更

## 系统拓扑
- A -> B -> C

## 初步判断
- 当前最可能根因
- 次要怀疑方向

## 已执行动作
- 已回滚什么
- 已限流什么
- 还在观察什么
```

## 已准备好的样例

当前仓库已经放了 9 份可直接用于测试的样例 dossier：

- [aliyun-001-order-redis-timeout-regression.md](/Users/zonyyueli/MiroFish/backend/sample_data/mimoroot_dossiers/aliyun-001-order-redis-timeout-regression.md)
- [aliyun-002-payment-rds-connection-exhaustion.md](/Users/zonyyueli/MiroFish/backend/sample_data/mimoroot_dossiers/aliyun-002-payment-rds-connection-exhaustion.md)
- [aliyun-003-ack-coredns-resolution-degradation.md](/Users/zonyyueli/MiroFish/backend/sample_data/mimoroot_dossiers/aliyun-003-ack-coredns-resolution-degradation.md)
- [aliyun-004-gateway-slb-healthcheck-flapping.md](/Users/zonyyueli/MiroFish/backend/sample_data/mimoroot_dossiers/aliyun-004-gateway-slb-healthcheck-flapping.md)
- [aliyun-005-rocketmq-consumer-lag-backpressure.md](/Users/zonyyueli/MiroFish/backend/sample_data/mimoroot_dossiers/aliyun-005-rocketmq-consumer-lag-backpressure.md)
- [aliyun-006-oss-sts-policy-regression.md](/Users/zonyyueli/MiroFish/backend/sample_data/mimoroot_dossiers/aliyun-006-oss-sts-policy-regression.md)
- [aliyun-007-search-tair-hotkey-avalanche.md](/Users/zonyyueli/MiroFish/backend/sample_data/mimoroot_dossiers/aliyun-007-search-tair-hotkey-avalanche.md)
- [aliyun-008-alb-ingress-routing-regression.md](/Users/zonyyueli/MiroFish/backend/sample_data/mimoroot_dossiers/aliyun-008-alb-ingress-routing-regression.md)
- [aliyun-009-rds-read-replica-lag-after-batch-job.md](/Users/zonyyueli/MiroFish/backend/sample_data/mimoroot_dossiers/aliyun-009-rds-read-replica-lag-after-batch-job.md)

这些样例覆盖了几类高频故障：

- 配置回归
- RDS 连接耗尽
- ACK / CoreDNS 解析故障
- SLB 健康检查抖动
- RocketMQ 消费积压
- OSS / STS 权限回归
- Redis/Tair 缓存雪崩
- ALB / Ingress 路由回归
- RDS 只读实例复制延迟

## 当前接口

已经补好的接口如下：

- `GET /api/diagnosis/dossier-samples`
- `POST /api/diagnosis/dossier/parse`
- `POST /api/diagnosis/dossier/parse-file`
- `POST /api/diagnosis/create`

使用样例创建 diagnosis 时，直接传：

```json
{
  "project_id": "proj_xxx",
  "sample_dossier": "aliyun-001-order-redis-timeout-regression"
}
```

如果你是直接粘贴 Markdown dossier，也可以这样传：

```json
{
  "project_name": "双十一支付故障沙箱",
  "dossier_markdown": "# 故障标题\n\n## 事件摘要\n- ...\n\n## 影响范围\n- ..."
}
```

如果你手头是 `md/txt/pdf` 文件，也可以直接上传到解析接口，后端会先抽文本，再走同一套 dossier 解析逻辑。

如果你自己上传材料并建了项目，不传 `sample_dossier` 也可以。  
当前 diagnosis runner 会优先读取项目的 `extracted_text.txt`，并把它包装成 dossier 风格上下文。
