# MimoRoot 领域模型设计

更新时间：2026-03-23  
适用范围：阿里云故障诊断 / RCA / 演化预测  
关联文档：[MimoRoot 阿里云故障诊断产品方案](/Users/zonyyueli/MiroFish/docs/mimoroot-aliyun-fault-diagnosis-plan.md)

---

## 1. 目标

这份文档定义 MimoRoot 的核心领域模型，用来回答三个问题：

1. 系统里“什么是对象”
2. 对象之间“怎么关联”
3. 故障证据“如何落到图谱里并支持诊断”

设计原则：

- 面向故障诊断，不追求抽象漂亮
- 优先服务于根因排序、严重度判断、影响面预测
- 能直接映射到 Zep 图谱和检索层
- 能直接服务多 Agent 诊断流程

---

## 2. 总体模型

MimoRoot 的领域模型不是“资源 CMDB”模型，也不是“告警平台”模型，而是三层叠加：

- 资源与依赖层
- 观测与证据层
- 故障与处置层

```mermaid
flowchart TB
    subgraph L1["资源与依赖层"]
        A1["Service"]
        A2["Application"]
        A3["ECS / Pod"]
        A4["RDS / Redis / MQ"]
        A5["SLB / Gateway / Domain"]
        A6["Region / VPC / Zone"]
    end

    subgraph L2["观测与证据层"]
        B1["Alarm"]
        B2["MetricAnomaly"]
        B3["LogPattern"]
        B4["TraceGroup"]
        B5["Deployment"]
        B6["ConfigChange"]
    end

    subgraph L3["故障与处置层"]
        C1["Incident"]
        C2["RootCauseHypothesis"]
        C3["ImpactScope"]
        C4["MitigationAction"]
        C5["Runbook"]
        C6["Team"]
    end

    L1 --> L2
    L2 --> L3
```

---

## 3. 核心实体定义

## 3.1 资源与依赖层实体

### `Application`

表示一个业务系统或产品域，例如：

- 交易系统
- 订单系统
- 用户系统

核心属性：

- `app_name`
- `business_domain`
- `owner_team`
- `criticality`
- `environment`

### `Service`

表示一个可部署、可调用、可观测的逻辑服务。

核心属性：

- `service_name`
- `service_type`
- `runtime`
- `language`
- `owner_team`
- `tier`
- `criticality`

说明：

- 这是诊断中的核心实体
- 根因、影响面、依赖传播基本都围绕它展开

### `ECSInstance`

表示阿里云 ECS 实例。

核心属性：

- `instance_id`
- `instance_name`
- `instance_type`
- `region_id`
- `zone_id`
- `vpc_id`
- `status`

### `ContainerPod`

表示容器或 Pod 级运行单元。

核心属性：

- `pod_name`
- `namespace`
- `cluster_name`
- `node_name`
- `status`

### `SLB`

表示负载均衡或接入层资源。

核心属性：

- `slb_id`
- `slb_name`
- `address`
- `listener_protocol`

### `RDSInstance`

表示数据库实例。

核心属性：

- `db_instance_id`
- `engine`
- `version`
- `region_id`
- `status`

### `RedisCluster`

表示 Redis / Tair 集群。

核心属性：

- `redis_instance_id`
- `redis_mode`
- `version`
- `region_id`

### `MQTopic`

表示消息队列 Topic / 队列。

核心属性：

- `mq_name`
- `topic_name`
- `message_model`
- `region_id`

### `Domain`

表示外部入口域名。

核心属性：

- `domain_name`
- `tls_enabled`
- `business_entry`

### `Region`

表示地域。

核心属性：

- `region_id`
- `region_name`

### `Zone`

表示可用区。

核心属性：

- `zone_id`
- `zone_name`

### `VPC`

表示网络边界。

核心属性：

- `vpc_id`
- `cidr_block`
- `region_id`

---

## 3.2 观测与证据层实体

### `Alarm`

表示一条告警记录。

核心属性：

- `alarm_name`
- `alarm_source`
- `alarm_level`
- `trigger_time`
- `recover_time`
- `metric_name`
- `threshold_rule`

### `MetricAnomaly`

表示指标异常，不等价于告警。

核心属性：

- `metric_name`
- `statistic_type`
- `baseline_value`
- `observed_value`
- `deviation_ratio`
- `window_start`
- `window_end`

### `LogPattern`

表示日志异常模式或错误簇。

核心属性：

- `pattern_name`
- `error_signature`
- `sample_message`
- `count`
- `first_seen_at`
- `last_seen_at`

### `TraceGroup`

表示一组链路异常。

核心属性：

- `trace_group_name`
- `error_rate`
- `p95_latency`
- `timeout_rate`
- `top_span_name`
- `upstream_service`
- `downstream_service`

### `Deployment`

表示一次发布、上线、灰度或回滚。

核心属性：

- `deploy_id`
- `deploy_type`
- `version`
- `operator`
- `start_time`
- `end_time`
- `status`

### `ConfigChange`

表示配置或运行参数变更。

核心属性：

- `change_id`
- `change_type`
- `operator`
- `target_key`
- `before_value`
- `after_value`
- `changed_at`

### `ActionTrailEvent`

表示云侧资源操作或 API 事件。

核心属性：

- `event_name`
- `resource_type`
- `resource_id`
- `operator`
- `event_time`

---

## 3.3 故障与处置层实体

### `Incident`

表示一次完整故障事件，是诊断主对象。

核心属性：

- `incident_id`
- `title`
- `detected_at`
- `resolved_at`
- `current_severity`
- `status`
- `summary`

### `RootCauseHypothesis`

表示根因假设，不是事实。

核心属性：

- `hypothesis_id`
- `hypothesis_text`
- `candidate_type`
- `confidence_score`
- `status`
- `evidence_count`
- `counter_evidence_count`

### `ImpactScope`

表示影响范围。

核心属性：

- `scope_id`
- `affected_service_count`
- `affected_resource_count`
- `estimated_user_impact`
- `estimated_order_loss`

### `MitigationAction`

表示止损或恢复动作。

核心属性：

- `action_id`
- `action_type`
- `operator`
- `started_at`
- `completed_at`
- `result`

### `Runbook`

表示标准处置流程。

核心属性：

- `runbook_name`
- `runbook_version`
- `trigger_condition`
- `owner_team`

### `Team`

表示责任团队或协作团队。

核心属性：

- `team_name`
- `team_type`
- `owner`
- `oncall_group`

### `HistoricalCase`

表示历史故障案例的抽象体。

核心属性：

- `case_id`
- `case_title`
- `root_cause_label`
- `severity`
- `case_summary`
- `resolution_summary`

---

## 4. 关系设计

关系设计要服务于诊断，不要追求百科式复杂度。

## 4.1 依赖关系

- `DEPENDS_ON`
  - `Service -> Service`
- `CALLS`
  - `Service -> Service`
- `HOSTED_ON`
  - `Service -> ECSInstance / ContainerPod`
- `CONNECTED_TO`
  - `Service -> RDSInstance / RedisCluster / MQTopic / SLB`
- `BELONGS_TO`
  - `Service -> Application`
- `LOCATED_IN`
  - `ECSInstance / RDS / Redis -> Region / Zone / VPC`

## 4.2 观测关系

- `ALERTS_ON`
  - `Alarm -> Service / Resource`
- `OBSERVED_IN`
  - `MetricAnomaly / LogPattern / TraceGroup -> Service / Resource`
- `CORRELATED_WITH`
  - `MetricAnomaly <-> LogPattern / TraceGroup / Alarm`
- `DETECTED_DURING`
  - `Alarm / MetricAnomaly / LogPattern -> Incident`

## 4.3 变更关系

- `TRIGGERED_BY`
  - `Incident -> Deployment / ConfigChange / ActionTrailEvent`
- `CHANGED_BY`
  - `Service / Resource -> Deployment / ConfigChange`

## 4.4 诊断关系

- `HAS_HYPOTHESIS`
  - `Incident -> RootCauseHypothesis`
- `SUPPORTED_BY`
  - `RootCauseHypothesis -> Alarm / MetricAnomaly / LogPattern / TraceGroup / Deployment`
- `REFUTED_BY`
  - `RootCauseHypothesis -> Evidence`
- `IMPACTS`
  - `Incident -> Service / Resource / Application`
- `MITIGATED_BY`
  - `Incident -> MitigationAction`
- `REFERENCES_RUNBOOK`
  - `Incident / RootCauseHypothesis -> Runbook`
- `SIMILAR_TO`
  - `Incident -> HistoricalCase`

---

## 5. 关键约束

## 5.1 `Incident` 是中心，而不是 `Alarm`

很多系统会错误地把“告警”当主对象。  
MimoRoot 必须把 `Incident` 作为聚合根。

原因：

- 一个 incident 可能包含多个 alarm
- 一个 alarm 未必构成 incident
- 根因和影响面是 incident 级，不是 alarm 级

## 5.2 `RootCauseHypothesis` 必须是显式实体

不要把根因只存在报告文本里。  
必须把假设结构化，才能：

- 比较多个候选根因
- 记录证据和反证
- 做排序
- 做训练与复盘

## 5.3 变更必须是一等公民

故障诊断里，`Deployment` 和 `ConfigChange` 经常是关键原因。  
所以它们不能只是事件日志，要有明确实体和关系。

## 5.4 历史案例必须结构化

不要只是把历史故障单当一段长文本。  
建议拆成：

- 标题
- 根因标签
- 故障时间线
- 影响面
- 处置动作
- 修复动作

---

## 6. 图谱子图设计

诊断时不需要全图，一般要构造一个 incident-centered subgraph。

```mermaid
flowchart TB
    I["Incident"] --> A["Alarm"]
    I --> M["MetricAnomaly"]
    I --> L["LogPattern"]
    I --> T["TraceGroup"]
    I --> D["Deployment"]
    I --> C["ConfigChange"]
    I --> H["RootCauseHypothesis"]
    I --> S["Impacted Services"]

    S --> U["Upstream Services"]
    S --> W["Downstream Services"]
    S --> R["Resources"]
```

诊断查询通常围绕这张子图展开，而不是全局扫描。

---

## 7. 证据模型

MimoRoot 的证据要标准化，否则 Agent 很难协同。

建议统一为 `Evidence` 抽象结构：

```json
{
  "evidence_id": "ev_xxx",
  "evidence_type": "metric | log | trace | change | topology | historical_case",
  "source_entity_id": "entity_xxx",
  "weight": 0.82,
  "direction": "support | refute",
  "summary": "订单服务错误率在发布后 3 分钟内从 0.2% 升至 18%",
  "observed_at": "2026-03-23T10:30:00+08:00"
}
```

说明：

- `support` 表示支持某个根因假设
- `refute` 表示反证某个根因假设

这样 `VerifierAgent` 可以统一处理各种证据。

---

## 8. 根因假设模型

建议 `RootCauseHypothesis` 使用统一 schema：

```json
{
  "hypothesis_id": "hyp_xxx",
  "candidate_entity": "deployment_20260323_001",
  "candidate_type": "Deployment",
  "hypothesis_text": "10:21 的订单服务发布引入了连接池配置错误，导致下游 Redis 超时，进而放大到 API Gateway 5xx",
  "confidence_score": 0.78,
  "supporting_evidence_ids": ["ev_1", "ev_2", "ev_3"],
  "refuting_evidence_ids": ["ev_8"],
  "status": "candidate"
}
```

状态建议：

- `candidate`
- `verified`
- `rejected`
- `resolved`

---

## 9. 严重度模型

严重度实体不一定要单独建节点，但模型必须清楚。

建议统一结构：

```json
{
  "current_severity": "P2",
  "predicted_severity_15m": "P1",
  "predicted_severity_30m": "P1",
  "escalation_probability": 0.71,
  "reasoning": [
    "受影响服务数量持续增加",
    "核心链路错误率仍在上升",
    "尚无有效缓解动作"
  ]
}
```

---

## 10. 影响面模型

建议 `ImpactScope` 使用以下统一结构：

```json
{
  "scope_id": "scope_xxx",
  "affected_services": ["order-service", "payment-service"],
  "affected_resources": ["redis-prod-01", "slb-api-prod"],
  "blast_radius_level": "high",
  "estimated_business_impact": "订单下单成功率下降 22%",
  "propagation_path": [
    "redis-prod-01",
    "order-service",
    "api-gateway"
  ]
}
```

---

## 11. 历史案例模型

历史故障不应只是原文文档，建议统一抽象为：

```json
{
  "case_id": "case_20250118_001",
  "case_title": "订单服务发布导致 Redis 连接池打满",
  "root_cause_label": "misconfigured_connection_pool",
  "severity": "P1",
  "primary_service": "order-service",
  "related_resources": ["redis-prod-01"],
  "trigger_event": "deployment",
  "summary": "发布后连接池参数错误导致 Redis 响应超时，重试放大导致网关错误率上涨",
  "resolution_summary": "回滚版本并恢复连接池配置"
}
```

这能支持：

- 历史相似度召回
- 根因分类先验
- 推荐缓解动作

---

## 12. 多 Agent 与领域模型的映射

每个 Agent 都不应该随意看全图，而应该看自己负责的实体和关系。

### `TelemetryAgent`

主要关注：

- `Alarm`
- `MetricAnomaly`
- `Service`
- `Resource`

### `LogAgent`

主要关注：

- `LogPattern`
- `Service`
- `Incident`

### `TraceAgent`

主要关注：

- `TraceGroup`
- `Service`
- `CALLS`

### `ChangeAgent`

主要关注：

- `Deployment`
- `ConfigChange`
- `ActionTrailEvent`
- `CHANGED_BY`

### `TopologyAgent`

主要关注：

- `Service`
- `Application`
- `DEPENDS_ON`
- `CALLS`
- `CONNECTED_TO`

### `HistoryAgent`

主要关注：

- `HistoricalCase`
- `SIMILAR_TO`
- `RootCauseHypothesis`

---

## 13. 建议的 ontology 初稿

如果直接改造 MiroFish 的 ontology 生成器，建议第一版只保留 10 个实体类型，先压缩到 MVP 可用范围：

1. `Service`
2. `InfrastructureResource`
3. `Alarm`
4. `MetricAnomaly`
5. `LogPattern`
6. `TraceGroup`
7. `Deployment`
8. `ConfigChange`
9. `Incident`
10. `Team`

对应关系建议第一版只保留：

1. `DEPENDS_ON`
2. `HOSTED_ON`
3. `ALERTS_ON`
4. `OBSERVED_IN`
5. `TRIGGERED_BY`
6. `CHANGED_BY`
7. `CORRELATED_WITH`
8. `IMPACTS`
9. `MITIGATED_BY`

这样可以先把系统跑起来，再扩成更细实体。

---

## 14. 数据入图建议

不要一开始就让 LLM 自由抽取全部故障语义。  
建议采用“结构化优先，文本补充”的策略。

### 优先结构化入图的数据

- 云资源基础信息
- 服务依赖信息
- 告警信息
- 发布记录
- 配置变更记录

### 适合文本入图的数据

- 历史故障单
- 复盘文档
- 日志异常摘要
- Trace 分析摘要

原因：

- 结构化数据适合做硬证据
- 文本数据适合补语义和历史记忆

---

## 15. 领域模型演化路线

### Phase 1：MVP

只做：

- `Service`
- `Alarm`
- `MetricAnomaly`
- `Deployment`
- `Incident`
- 基本依赖关系

### Phase 2：增强 RCA

增加：

- `LogPattern`
- `TraceGroup`
- `ConfigChange`
- `HistoricalCase`

### Phase 3：扩散预测与治理

增加：

- `ImpactScope`
- `MitigationAction`
- `Runbook`
- `Team`

---

## 16. 最终建议

MimoRoot 的领域模型必须始终围绕这条主线：

> **Incident 为中心，Evidence 为依据，Hypothesis 为推理对象，Impact 为输出对象。**

只要坚持这个原则，就不会把系统做成：

- 一个普通 CMDB
- 一个普通告警大盘
- 一个普通日志检索页面

而会逐步演化成真正的故障诊断平台。

