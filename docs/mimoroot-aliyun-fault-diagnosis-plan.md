# MimoRoot 阿里云故障诊断产品方案

更新时间：2026-03-23  
方案类型：基于 MiroFish 的产品改造方案  
目标产品名：**MimoRoot**

---

## 1. 一句话定义

**MimoRoot** 是一个面向阿里云场景的多源观测、图谱推理、根因诊断与故障演化预测平台。

它的目标不是简单做“告警聚合”，而是把：

- 指标
- 日志
- Trace
- 变更事件
- 云资源拓扑
- 历史故障单

统一映射成一个可推理的故障知识图谱，再用多 Agent 协作输出：

- 根因候选排序
- 当前故障严重程度判断
- 后续 30/60 分钟演化趋势
- 影响范围预测
- 处置建议和复盘报告

---

## 2. 为什么适合从 MiroFish 改

MiroFish 本身不是故障诊断系统，但它已经有了故障诊断很需要的几块骨架：

- `graph`：可以把输入材料构造成结构化知识图谱
- `report agent`：可以基于检索结果生成诊断报告
- `project / task / report`：已经有完整状态流转和文件落盘
- `interaction`：后续可以扩成交互式诊断 Copilot

不适合直接保留的部分：

- 社交媒体 ontology
- Twitter / Reddit 环境
- 人格化 Agent Profile
- 舆情动作系统

所以正确路线不是“在 MiroFish 上打补丁”，而是：

> 保留它的图谱编排和报告体系，替换它的社交仿真语义。

---

## 3. 产品定位

### 3.1 目标用户

- 云平台 SRE
- 中台稳定性团队
- 应用运维团队
- 故障值班工程师
- 复盘和治理团队

### 3.2 核心问题

MimoRoot 要解决的是这 4 个问题：

1. **现在到底坏在哪**
2. **最可能的根因是什么**
3. **还会不会继续扩散**
4. **该优先做什么动作止损**

### 3.3 非目标

MimoRoot 不是：

- 通用 AIOps 大盘
- 纯监控告警平台
- 纯日志平台
- 纯链路分析平台

它的核心是：**诊断与推演**。

---

## 4. 产品总览

```mermaid
flowchart LR
    A["阿里云数据源<br/>CloudMonitor / ARMS / SLS / ActionTrail / CMDB"] --> B["数据标准化与特征抽取"]
    B --> C["故障知识图谱"]
    C --> D["当前故障上下文组装"]
    D --> E["多 Agent 诊断引擎"]
    E --> F["根因候选排序"]
    E --> G["严重度预测"]
    E --> H["影响面与传播预测"]
    F --> I["诊断报告"]
    G --> I
    H --> I
    I --> J["交互式诊断工作台"]
```

---

## 5. 典型使用场景

### 5.1 实时故障诊断

场景：

- 线上业务 5xx 暴涨
- ARMS Trace 变慢
- CloudMonitor 多个告警同时触发

系统输出：

- 当前严重度：`P1`
- Top 3 根因候选
- 受影响服务列表
- 推荐动作：回滚、限流、切流、重启、扩容

### 5.2 故障演化预测

场景：

- 当前只是 Redis 命中率下降
- 但上游服务重试风暴已经开始

系统输出：

- 预计 15 分钟内扩散到 API Gateway
- 预计 30 分钟内订单核心链路错误率会继续上升
- 建议先对高并发入口做降级

### 5.3 复盘与相似案例召回

场景：

- 故障已处理完

系统输出：

- 根因链路图
- 时间线还原
- 类似历史故障
- 治理建议

---

## 6. 数据源设计

MimoRoot 的诊断质量取决于数据源覆盖。

### 6.1 建议接入的数据

- `CloudMonitor`
  - 指标、告警、阈值突破、资源健康
- `ARMS`
  - APM、Trace、调用时延、错误率、慢调用
- `SLS`
  - 应用日志、网关日志、异常模式
- `ActionTrail`
  - 配置变更、权限变更、发布、资源操作
- `CMDB / 自建拓扑`
  - 服务依赖、资源归属、环境信息
- `历史故障单`
  - 根因、影响范围、处置动作、恢复时间
- `变更系统`
  - 发布记录、灰度、回滚、配置上线

### 6.2 数据标准化

所有数据先转为统一事件模型：

```json
{
  "event_id": "evt_xxx",
  "event_type": "metric_anomaly | log_pattern | trace_anomaly | deployment | config_change | incident",
  "source": "cloudmonitor",
  "resource_id": "ecs-xxx",
  "service": "order-service",
  "timestamp": "2026-03-23T10:12:00+08:00",
  "severity": "high",
  "payload": {}
}
```

这一步是整个系统的入口适配层。

---

## 7. 故障知识图谱设计

这里是产品核心。

### 7.1 实体设计

建议的核心实体类型：

- `Service`
- `Application`
- `ECSInstance`
- `ContainerPod`
- `SLB`
- `RDSInstance`
- `RedisCluster`
- `MQTopic`
- `Domain`
- `Region`
- `Alarm`
- `MetricAnomaly`
- `LogPattern`
- `TraceGroup`
- `Deployment`
- `ConfigChange`
- `Incident`
- `MitigationAction`
- `Team`
- `Runbook`

### 7.2 关系设计

建议的核心关系：

- `DEPENDS_ON`
- `CALLS`
- `HOSTED_ON`
- `CONNECTED_TO`
- `BELONGS_TO`
- `ALERTS_ON`
- `OBSERVED_IN`
- `TRIGGERED_BY`
- `CHANGED_BY`
- `CORRELATED_WITH`
- `IMPACTS`
- `MITIGATED_BY`
- `SIMILAR_TO`

### 7.3 图谱的作用

图谱不是为了“漂亮可视化”，而是为了把故障证据从孤立点变成可推理网络。

例如：

- 一个 `Alarm` 不是单点事件，而是和某个 `Service`、某个 `MetricAnomaly`、某个 `Deployment`、某个 `Incident` 有因果或相关关系
- 一个 `Service` 不只是名字，还带上游、下游、资源承载、历史故障和责任团队

```mermaid
flowchart TB
    A["Deployment"] -->|TRIGGERED_BY| B["Service A"]
    B -->|CALLS| C["Service B"]
    C -->|HOSTED_ON| D["ECS / Pod"]
    C -->|CONNECTED_TO| E["Redis"]
    C -->|ALERTS_ON| F["Alarm"]
    F -->|OBSERVED_IN| G["MetricAnomaly"]
    G -->|CORRELATED_WITH| H["Incident"]
```

---

## 8. 多 Agent 诊断引擎

这里不再是 MiroFish 里的“社交角色”，而是“诊断专家角色”。

### 8.1 Agent 划分

- `TelemetryAgent`
  - 看指标、告警、趋势变化
- `LogAgent`
  - 看错误模式、异常关键词、日志聚类
- `TraceAgent`
  - 看调用链断点、慢节点、失败传播
- `ChangeAgent`
  - 看部署、配置、权限、扩缩容事件
- `TopologyAgent`
  - 看依赖图、关键节点、blast radius
- `HistoryAgent`
  - 查相似故障案例
- `HypothesisAgent`
  - 生成根因假设
- `VerifierAgent`
  - 证据交叉验证，剔除虚假假设
- `CommanderAgent`
  - 汇总结论，输出诊断报告和建议

### 8.2 协作方式

```mermaid
flowchart LR
    T["TelemetryAgent"] --> H["HypothesisAgent"]
    L["LogAgent"] --> H
    R["TraceAgent"] --> H
    C["ChangeAgent"] --> H
    P["TopologyAgent"] --> H
    Y["HistoryAgent"] --> H
    H --> V["VerifierAgent"]
    V --> M["CommanderAgent"]
    M --> O["诊断结果"]
```

### 8.3 为什么要多 Agent

因为故障诊断不是单一证据问题。

常见现实情况是：

- 指标异常不代表根因
- 日志报错可能只是结果
- Trace 断点可能是传播点，不是起因
- 发布事件和异常时间接近，但不一定真是元凶

多 Agent 的价值是：

- 把多个证据面平铺开
- 先各自判断
- 再做合并和验证

---

## 9. 根因排序设计

### 9.1 不能只靠大模型直觉

必须采用混合评分。

建议公式：

```text
FinalScore =
0.35 * RuleEvidenceScore +
0.30 * TopologyImpactScore +
0.20 * HistoricalSimilarityScore +
0.15 * TemporalAnomalyScore
```

### 9.2 四类分数含义

- `RuleEvidenceScore`
  - 是否有明确因果证据
  - 是否匹配已知故障模式
- `TopologyImpactScore`
  - 是否位于关键依赖路径
  - 是否处于传播中心
- `HistoricalSimilarityScore`
  - 是否和历史故障案例高度相似
- `TemporalAnomalyScore`
  - 异常是否最早出现
  - 时间关联是否紧密

### 9.3 输出形式

不要只输出一个根因，建议输出：

- Top 1 根因候选
- Top 2 备选根因
- Top 3 低置信候选

每个都给：

- 置信度
- 支撑证据
- 反证

---

## 10. 严重度预测设计

### 10.1 预测目标

建议先做分类而不是回归：

- `P1`
- `P2`
- `P3`
- `P4`

或者：

- `Critical`
- `High`
- `Medium`
- `Low`

### 10.2 特征来源

- 当前告警级别和数量
- 错误率/时延变化斜率
- 影响服务数量
- 关键路径覆盖度
- 是否命中核心资源
- 是否发生在发布后窗口期
- 历史相似事件的最终等级

### 10.3 输出

- 当前等级
- 15 分钟预测等级
- 30 分钟预测等级
- 升级概率

---

## 11. 故障演化与影响面预测

MimoRoot 不只判断当前根因，还要判断扩散路径。

### 11.1 预测对象

- 哪些下游服务会受影响
- 哪些入口流量会被放大
- 哪些共享资源可能成为第二个故障点

### 11.2 依赖的推理要素

- 拓扑依赖图
- 请求路径
- 熔断/重试逻辑
- 资源共享关系
- 历史传播模式

### 11.3 输出形式

```mermaid
flowchart LR
    A["当前故障点"] --> B["一级影响服务"]
    B --> C["二级扩散服务"]
    C --> D["核心业务链路风险"]
```

输出给用户的是：

- 传播树
- 影响半径
- 高风险节点
- 推荐优先切断点

---

## 12. 诊断报告设计

报告应该是 MimoRoot 的强项，因为 MiroFish 已经有 Report Agent 基础。

### 12.1 报告结构建议

1. 事件概览
2. 当前严重度判断
3. Top-K 根因候选
4. 关键证据
5. 影响范围预测
6. 演化趋势预测
7. 推荐处置动作
8. 相似历史案例
9. 风险与不确定性说明

### 12.2 报告风格

要求：

- 先给结论
- 再给证据
- 明确区分“事实”与“推测”
- 给出不确定性说明

---

## 13. 产品界面设计

建议沿用 MiroFish 的工作流思路，但改成故障诊断流程。

### 13.1 建议的 5 步工作流

```mermaid
flowchart LR
    A["Step 1<br/>故障接入"] --> B["Step 2<br/>图谱建模"]
    B --> C["Step 3<br/>诊断分析"]
    C --> D["Step 4<br/>演化预测"]
    D --> E["Step 5<br/>报告与交互"]
```

### 13.2 页面建议

- 故障总览页
  - 告警摘要、当前等级、影响范围
- 证据图谱页
  - 实体关系图、依赖链、异常节点
- 诊断工作台
  - 多 Agent 观点、根因排序
- 演化预测页
  - 影响扩散图、严重度趋势
- 复盘页
  - 时间线、根因链、处置建议

---

## 14. 基于现有 MiroFish 的代码改造建议

## 14.1 可以保留的模块

- `backend/app/models/project.py`
- `backend/app/models/task.py`
- `backend/app/services/graph_builder.py`
- `backend/app/services/zep_entity_reader.py`
- `backend/app/services/report_agent.py`
- `backend/app/api/report.py`

这些模块的价值在于：

- 状态流转
- 图谱构建编排
- 报告生成和分章节落盘

## 14.2 需要重写的模块

- `backend/app/services/ontology_generator.py`
  - 改成故障域 ontology
- `backend/app/services/oasis_profile_generator.py`
  - 废弃，改成“故障实体上下文构建器”
- `backend/app/services/simulation_config_generator.py`
  - 改成“诊断配置与推演参数生成器”
- `backend/app/services/simulation_runner.py`
  - 改成“诊断引擎执行器”
- `backend/scripts/run_parallel_simulation.py`
  - 废弃，改成多 Agent 诊断执行脚本或服务内执行器

## 14.3 建议新增模块

- `backend/app/services/aliyun_ingestors.py`
- `backend/app/services/topology_sync.py`
- `backend/app/services/incident_graph_builder.py`
- `backend/app/services/root_cause_ranker.py`
- `backend/app/services/severity_predictor.py`
- `backend/app/services/blast_radius_estimator.py`
- `backend/app/services/history_case_retriever.py`
- `backend/app/services/diagnosis_agents.py`

---

## 15. 推荐技术架构

### 15.1 MVP 架构

先不追求超复杂，第一期建议：

- Flask 保留
- Zep 保留
- LLM 保留
- OASIS 去掉
- 增加阿里云数据接入器
- 增加规则引擎和根因排序器

```mermaid
flowchart TB
    subgraph Input["输入层"]
        A1["CloudMonitor"]
        A2["ARMS"]
        A3["SLS"]
        A4["ActionTrail"]
        A5["历史故障单"]
    end

    subgraph Core["核心层"]
        B1["标准化事件层"]
        B2["故障知识图谱"]
        B3["多 Agent 诊断引擎"]
        B4["根因排序器"]
        B5["严重度预测器"]
        B6["影响面预测器"]
    end

    subgraph Output["输出层"]
        C1["诊断报告"]
        C2["交互式工作台"]
        C3["复盘归档"]
    end

    Input --> Core
    Core --> Output
```

### 15.2 后续增强架构

第二期再加：

- 实时流式接入
- 事件总线
- 向量召回
- 案例库
- 规则引擎配置化

---

## 16. MVP 版本建议

### 16.1 第一阶段

先实现：

- 历史故障接入
- 当前故障证据汇聚
- 图谱构建
- 根因排序
- 诊断报告

不要先做：

- 复杂多轮推演
- 自动处置
- 自由式仿真世界

### 16.2 第二阶段

增加：

- 严重度预测
- 扩散路径预测
- 相似历史案例召回

### 16.3 第三阶段

增加：

- 交互式 RCA Copilot
- 自动复盘
- 推荐处置动作闭环

---

## 17. 风险与难点

### 17.1 最大风险不是模型，而是数据质量

如果数据源打不通，或者拓扑不完整，系统再聪明也难做高质量 RCA。

### 17.2 LLM 不能直接替代规则和证据

必须避免：

- 纯 prompt 根因诊断
- 无证据输出高置信结论

### 17.3 需要明确“事实”和“推测”

报告中必须标注：

- 哪些是硬证据
- 哪些是候选推断

### 17.4 阿里云场景有强领域耦合

比如：

- 云资源命名
- 指标语义
- 发布流程
- VPC / SLB / RDS / Redis 依赖结构

这些都需要领域适配。

---

## 18. 最终建议

如果你真要把 MiroFish 改成阿里云故障诊断产品，我建议产品方向就定为：

> **MimoRoot：面向阿里云故障的多源观测、图谱推理与根因推演平台**

第一期不要执着保留“社交模拟壳”，而是直接把核心能力收敛到：

- 多源数据接入
- 故障知识图谱
- 多 Agent 证据分析
- 根因排序
- 严重度与扩散预测
- 报告输出

这样最稳，也最有机会做成真正可用的产品。

---

## 19. 下一步建议

建议马上进入以下 3 个产出：

1. 领域 ontology 初稿
2. 系统架构与模块拆分清单
3. MVP 开发计划

如果继续推进，我下一步可以直接给你补两份文档：

- `MimoRoot 领域模型设计`
- `MimoRoot 基于 MiroFish 的代码改造清单`

