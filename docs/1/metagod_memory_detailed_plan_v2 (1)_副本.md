# Metagod Memory 详细方案（阿里云约束版）

## 0. 一句话结论

**先做一个“可演进的 Memory MVP”，不要一步到位做全量 AI-native Memory Brain。**

在当前约束下，最稳的路线是：

- **保留现有 Spring AI Alibaba 多智能体诊断流程**：`explore -> plan -> execute -> elevate -> output`
- **新增一个独立的 Python Memory Service**
- **向量检索继续复用现有 ES 能力**
- **图关系统一落阿里云 GDB**
- **长期记忆先收敛到 case / pattern / action / graph / feedback 五类对象**
- **mem0 可以借，但不要当成最终业务内核**

这个方向的本质，是把“历史故障资产”升级成一层**可检索、可推理、可回写、可持续整理**的诊断记忆基础设施，而不是再做一个普通 RAG 知识库。

---

## 1. 背景与目标

### 1.1 现状

目前已经有一条基于 Spring AI Alibaba 的多智能体诊断主流程：

- `explore`
- `plan`
- `execute`
- `elevate`
- `output`

这条链路已经是很好的“编排骨架”，不应该推翻重做。

### 1.2 缺口

当前缺的不是另一个 Agent，而是一层**长期诊断记忆能力**：

- 把历史故障结构化沉淀
- 对新故障做相似案例召回
- 对候选根因做证据增强
- 把诊断结果和人工反馈回写
- 让多智能体共享同一套诊断知识底座

### 1.3 当前约束

- 基础设施必须落在**阿里云**
- 向量检索已经有一套 **ES 向量 RAG**
- 图数据库必须使用 **阿里云 GDB**
- 希望**几天内先做出一版**
- 更倾向 **Python 实现 memory，OpenAPI 暴露接口**
- Java 侧不希望大改

所以这不是“选最潮方案”的问题，而是“选**最快跑通且后续不推翻**的方案”的问题。

---

## 2. 设计原则

### 2.1 不推翻主链路，只外挂 Memory Service

**主链路不动**：

- Spring AI Alibaba 继续做 agent orchestration
- Java 继续做流程编排、工具调用、上下文路由

**新增能力外挂**：

- Python 独立做 `memory-service`
- Java 通过 OpenAPI 调 `memory-service`

这样做的好处：

1. 不破坏现有 `explore/plan/execute/elevate/output` 流程
2. Memory 可以快速独立迭代
3. 以后想重写 memory 内核也不影响 Java 主链路
4. 更容易说服领导：这是“增强层”，不是“重构工程”

### 2.2 先做“诊断记忆”，不是“聊天记忆”

要分清两件事：

- **Chat Memory**：服务会话连续性
- **Diagnostic Memory**：服务故障诊断质量

Metagod 要建设的是后者。

长期记忆的核心对象不是聊天记录，而是：

- 历史故障案例
- 故障模式
- 处置动作
- 服务关系
- 反馈记录

### 2.3 先做“可演进 MVP”

第一版不要一上来就做：

- 复杂图谱在线推理
- 完整遗忘曲线
- 多 agent 个性记忆
- 实时 stream ingestion
- 一整套知识治理平台

第一版只做：

- 历史故障导入
- `case_card` 结构化
- 相似案例检索
- 模式归纳
- 图关系入库
- 给主流程返回 `diagnostic_signal`
- 反馈回写

---

## 3. 整体架构

```mermaid
flowchart LR
    A[Spring AI Alibaba Multi-Agent Flow] --> B[Memory Gateway Client]
    B --> C[Python Memory Service]

    C --> D[ES / Vector + Keyword Retrieval]
    C --> E[Alibaba Cloud GDB]
    C --> F[Metadata Store]
    C --> G[OSS Raw Incident Reports]
    C --> H[Background Consolidation Jobs]

    A --> I[Explore]
    A --> J[Plan]
    A --> K[Execute]
    A --> L[Elevate]
    A --> M[Output]
```

### 3.1 Java / Spring AI Alibaba 层

负责：

- Agent 编排
- Prompt / Tool orchestration
- 阶段间状态流转
- 最终报告输出
- 业务流程控制

### 3.2 Memory Gateway Client（Java 内部）

负责：

- 调用 `memory-service`
- 根据不同阶段组装请求
- 统一 memory 降级策略
- 做缓存和超时控制

### 3.3 Python Memory Service

负责：

- 历史故障摄入
- case/pattern/action/feedback 管理
- 混合检索
- 图关系读写
- 反馈回写
- consolidation 后台任务

### 3.4 ES

继续复用已有：

- 向量召回
- 关键词检索
- metadata filter
- hybrid retrieval

### 3.5 阿里云 GDB

负责：

- case / pattern / service / action / root_cause 关系图
- 多跳关系查询
- 轻图谱展示
- graph-based context augmentation

### 3.6 Metadata Store

建议用一套关系库存：

- `case_card`
- `pattern_cluster`
- `feedback_record`
- `job_status`
- `manual_review`

### 3.7 OSS

负责：

- 原始故障报告
- 导入文件
- 中间解析结果
- 快照归档

---

## 4. 为什么不是直接 all-in mem0

### 4.1 mem0 能做什么

mem0 开源版已经提供：

- Python/Node 自托管版本
- REST API Server
- OpenAPI `/docs`
- memory CRUD / search / reset 能力
- 多种 vector store 支持
- Graph Memory 能力

所以 mem0 很适合用来快速起一个 memory 原型。

### 4.2 mem0 为什么不能直接当最终方案

#### 原因 1：Graph Memory 不直接适配阿里云 GDB

mem0 Graph Memory 官方支持的后端是：

- Neo4j
- Memgraph
- Neptune
- Kuzu
- Apache AGE

没有阿里云 GDB。

#### 原因 2：Graph Memory 不是诊断排序引擎

mem0 的 graph 只是并行返回 `relations` 增强上下文，不会自动重排向量结果，更不会替你完成根因排序、证据对齐、plan 优先级计算。

#### 原因 3：你的业务语义更强

Metagod 需要定义的是：

- `incident_snapshot`
- `case_card`
- `pattern_cluster`
- `action_template`
- `diagnostic_signal`
- 多阶段 memory 视图

这部分是诊断领域模型，不是通用 memory SDK 能替代的。

### 4.3 正确结论

- **mem0 可以做参考实现或原型加速器**
- **不能直接作为最终业务内核**

---

## 5. 长期 Memory 总体方案

### 5.1 长期记忆不只是“故障案例库”

长期记忆至少包括五类：

#### 1. Case Memory
- 历史故障案例
- 复盘摘要
- 相似案例引用

#### 2. Pattern Memory
- 高频症状模式
- 错误码模式
- 根因模式
- 处置模板

#### 3. Action Memory
- 检查动作模板
- Runbook
- 缓解动作
- 风险动作约束

#### 4. Graph Memory
- case -> pattern
- symptom -> root cause
- service -> service
- action -> root cause
- team -> service
- change -> incident

#### 5. Feedback Memory
- 哪个建议被采纳
- 哪个 hypothesis 被证伪
- 哪个 case 命中率高
- 哪个模式误报多

### 5.2 工作记忆与长期记忆分层

#### 长期记忆
跨会话、跨故障复用：
- case
- pattern
- action
- graph
- feedback

#### 工作记忆
只服务当前 incident：
- 已确认事实
- 已排除假设
- 当前 top hypotheses
- 缺失证据
- 新增证据
- 下一步动作

### 5.3 多智能体如何消费

不是每个 agent 自己存一份长期记忆，而是：

> **一个共享 Long-Term Memory + 不同阶段的检索视图**

#### Explore
取：
- 相似案例
- 高频症状模式
- 初始排查入口

#### Plan
取：
- 高命中验证动作
- 典型 plan 模板
- 根因模式簇

#### Execute
取：
- Runbook
- 检查动作
- 风险提示

#### Elevate
取：
- 团队关系
- 服务 owner
- 历史升级路径

#### Output
取：
- 相似案例引用
- 证据优先级
- 报告模板片段

---

## 6. 本体、记忆对象、检索视图的关系

这里要明确区分四层：

### 6.1 本体层（Ontology）
回答：
- 世界里有什么对象
- 对象之间有什么关系
- 系统可以执行什么动作

### 6.2 记忆对象层（Memory Objects）
回答：
- 这些知识在系统里怎么存
- 怎么检索
- 怎么回写

### 6.3 检索视图层（Memory Views）
回答：
- Explore 看什么
- Plan 看什么
- Execute 看什么
- Output 看什么

### 6.4 工作记忆层（Working Memory）
回答：
- 当前故障已确认什么
- 哪些假设被排除了
- 下一步看什么

### 6.5 采用“轻本体 + 工程映射”方式

#### MVP 轻本体对象
- Incident
- Service
- Symptom
- ErrorCode
- Evidence
- RootCause
- Action
- TimeWindow
- ImpactScope
- ChangeEvent

#### MVP 轻本体关系
- occurs_on
- supports
- contradicts
- triggered_by
- belongs_to_pattern
- resolved_by
- impacts

#### MVP 轻本体动作
- check_logs
- compare_config
- inspect_change
- verify_dependency
- rollback_candidate_change
- validate_recovery

然后把这套轻本体映射成工程对象：

- `incident_snapshot`
- `case_card`
- `pattern_cluster`
- `action_template`
- `memory_edge`
- `feedback_record`
- `diagnostic_signal`

---

## 7. 核心工程对象模型

### 7.1 `incident_raw`
原始故障文档元数据

```json
{
  "incident_id": "inc_202603_001",
  "title": "订单服务 5xx 激增",
  "source": "manual_upload",
  "oss_url": "oss://bucket/path/report.md",
  "created_at": "2026-03-30T10:00:00Z",
  "status": "parsed"
}
```

### 7.2 `incident_snapshot`
当前故障输入协议

```json
{
  "service": "order-service",
  "symptoms": ["5xx 激增", "RT 上升"],
  "error_codes": ["HTTP_500"],
  "impact_scope": ["下单链路"],
  "time_window": {
    "start": "2026-03-30T10:00:00Z",
    "end": "2026-03-30T10:15:00Z"
  },
  "recent_changes": ["deploy_123"],
  "evidence": ["发布后 3 分钟开始异常"],
  "excluded_items": ["网关无异常"]
}
```

### 7.3 `case_card`
结构化历史故障案例

```json
{
  "case_id": "case_xxx",
  "incident_id": "inc_202603_001",
  "service": "order-service",
  "severity": "P1",
  "symptoms": ["5xx 激增", "平均 RT 抬升"],
  "error_codes": ["HTTP_500", "DB_TIMEOUT"],
  "root_cause": "发布后连接池参数错误",
  "mitigation_actions": ["回滚发布", "重启连接池"],
  "impact_scope": ["下单链路", "支付前置检查"],
  "embedding_ref": "es_doc_xxx",
  "status": "approved"
}
```

### 7.4 `pattern_cluster`
模式簇

```json
{
  "pattern_id": "pattern_xxx",
  "name": "发布后连接池异常模式",
  "symptom_pattern": ["RT 抬升", "5xx 增加", "DB timeout"],
  "root_cause_candidates": ["连接池参数错误", "DB 侧连接泄露"],
  "typical_actions": ["检查发布变更", "回滚配置", "检查连接池指标"],
  "support_cases": ["case_1", "case_2", "case_3"],
  "confidence": 0.82
}
```

### 7.5 `action_template`
动作模板

```json
{
  "action_id": "act_xxx",
  "name": "检查发布变更",
  "category": "verification",
  "steps": [
    "查询最近 2h 发布记录",
    "比对配置差异",
    "确认连接池参数变更"
  ],
  "applicable_patterns": ["pattern_xxx"]
}
```

### 7.6 `memory_edge`
关系边

```json
{
  "edge_id": "edge_xxx",
  "source_type": "case",
  "source_id": "case_xxx",
  "target_type": "pattern",
  "target_id": "pattern_xxx",
  "relation": "belongs_to_pattern",
  "weight": 0.91
}
```

### 7.7 `feedback_record`
反馈记录

```json
{
  "feedback_id": "fb_xxx",
  "incident_id": "inc_live_001",
  "case_id": "case_xxx",
  "accepted": true,
  "final_root_cause": "连接池参数错误",
  "effective_actions": ["回滚发布"],
  "operator_comment": "Top1 命中",
  "created_at": "2026-03-30T12:10:00Z"
}
```

### 7.8 `diagnostic_signal`
给 Java 多智能体和前端消费的结构化输出

```json
{
  "summary": "更像发布后连接池异常模式",
  "top_hypotheses": [
    {
      "name": "连接池参数错误",
      "confidence": 0.82
    },
    {
      "name": "数据库连接泄露",
      "confidence": 0.61
    }
  ],
  "supporting_evidence": [
    "异常开始时间与发布窗口一致",
    "历史案例 case_123 命中"
  ],
  "contradicting_evidence": [
    "网关层未见同步异常"
  ],
  "missing_evidence": [
    "连接池活跃连接数",
    "发布差异明细"
  ],
  "recommended_checks": [
    "检查最近 2h 发布记录",
    "核对连接池参数"
  ],
  "similar_cases": ["case_123", "case_456"],
  "pattern_cluster": ["pattern_publish_connection_pool"],
  "diagnostic_gaps": ["缺少数据库侧指标"]
}
```

---

## 8. 数据存储分工

### 8.1 ES
负责：
- 文本检索
- 向量检索
- hybrid retrieval
- metadata filter

### 8.2 阿里云 GDB
负责：
- case / pattern / service / action / root_cause 的关系图
- 多跳关系查询
- graph augmentation
- 轻图谱视图所需的点边

### 8.3 Metadata DB
负责：
- `case_card`
- `pattern_cluster`
- `feedback_record`
- `job_status`
- `manual_review`

### 8.4 OSS
负责：
- 原始故障报告
- 中间解析结果
- 导入原件归档

---

## 9. 检索链路设计

原则：

> **主干靠结构化案例推理，语义检索只做补召回。**

### 9.1 输入标准化
先把当前故障统一成 `incident_snapshot`。

### 9.2 检索步骤

#### Step 1：规则过滤
按以下字段做粗过滤：
- 服务名
- 错误码
- 严重度
- 时间窗口
- 变更相关性

#### Step 2：ES 关键词召回
使用：
- 服务
- 症状词
- 错误码
- 根因关键词

#### Step 3：ES 向量召回
对 `incident_snapshot` 生成向量，拿 top-k case。

#### Step 4：Pattern 检索
从 `pattern_cluster` 召回候选模式。

#### Step 5：GDB 关系扩展
对 top case / pattern 做图扩展：
- 找相邻 root_cause
- 找关联 actions
- 找服务上下游
- 找历史共现模式

#### Step 6：业务 rerank
建议先用规则+权重版：

```text
FinalScore =
0.40 * CaseSimilarity +
0.20 * PatternMatch +
0.15 * ErrorCodeMatch +
0.15 * GraphSupport +
0.10 * FeedbackConfidence
```

---

## 10. 与现有 Spring AI Alibaba 流程的集成

### 10.1 原则
Memory 不改主流程，只增强每个阶段。

### 10.2 每个阶段如何接入

#### Explore
调用 `/memory/context`，拿：
- 相似案例
- 高频症状模式
- 初始排查入口

#### Plan
调用 `/memory/context`，拿：
- 验证动作模板
- 典型 plan 路径
- 根因模式

#### Execute
调用 `/memory/context`，拿：
- Runbook
- 风险提示
- 操作约束

#### Elevate
调用 `/memory/context`，拿：
- 团队/服务关系
- 历史升级路径
- owner 信息

#### Output
调用 `/memory/context`，拿：
- 相似案例引用
- 证据优先级
- 报告模板片段

### 10.3 Java 侧建议增加统一 Gateway

```java
public interface MemoryGateway {
    MemoryBundle getContext(String stage, IncidentSnapshot snapshot);
    SearchResult search(IncidentSnapshot snapshot);
    IngestResult ingest(IncidentFile file);
    void feedback(FeedbackRecord feedback);
}
```

---

## 11. OpenAPI 草案

### 11.1 `POST /ingest/incidents`
导入历史故障

请求：

```json
{
  "source": "upload",
  "files": [
    {
      "oss_url": "oss://bucket/incidents/001.md",
      "file_type": "markdown"
    }
  ],
  "metadata": {
    "team": "stability",
    "domain": "order"
  }
}
```

响应：

```json
{
  "incident_id": "inc_001",
  "parse_status": "success",
  "preview": {
    "title": "订单服务 5xx 激增",
    "service": "order-service",
    "symptoms": ["5xx 激增", "RT 上升"],
    "root_cause": "待确认"
  }
}
```

### 11.2 `POST /memory/search`
相似记忆检索

请求：

```json
{
  "incident_snapshot": { ... },
  "top_k": 10
}
```

响应：

```json
{
  "similar_cases": [...],
  "matched_patterns": [...],
  "graph_relations": [...]
}
```

### 11.3 `POST /memory/context`
生成阶段上下文

请求：

```json
{
  "stage": "plan",
  "incident_snapshot": { ... }
}
```

响应：

```json
{
  "stage": "plan",
  "bundle": {
    "similar_cases": [...],
    "recommended_checks": [...],
    "pattern_cluster": [...],
    "risk_hints": [...]
  }
}
```

### 11.4 `POST /memory/feedback`
反馈回写

请求：

```json
{
  "incident_id": "inc_live_001",
  "final_root_cause": "连接池参数错误",
  "accepted_hypothesis": "连接池参数错误",
  "effective_actions": ["回滚发布"],
  "rejected_hypotheses": ["网关异常"],
  "operator_comment": "Top1 命中"
}
```

响应：

```json
{
  "status": "accepted",
  "updated_objects": ["case_123", "pattern_22"]
}
```

---

## 12. 5 天可演示实施计划

### Day 1：脚手架与模型
- 起 FastAPI 工程
- 定义对象模型
- 接 OSS
- 接 ES
- 接 GDB
- 建 metadata 表

### Day 2：导入链路
- `POST /ingest/incidents`
- 原始故障 -> `case_card`
- 基础抽取
- 存 OSS / metadata / ES

### Day 3：检索链路
- `POST /memory/search`
- keyword + vector 混合召回
- pattern 检索
- 简单 rerank

### Day 4：图关系与 context
- 写 GDB edges
- `POST /memory/context`
- Java explore / plan 接通

### Day 5：反馈与汇报
- `POST /memory/feedback`
- 简单 consolidation job
- 准备 demo 页面与领导汇报稿

---

## 13. 给领导怎么讲

### 13.1 领导版一句话
**我们不重做现有故障诊断链路，只是在 Spring AI Alibaba 多智能体流程旁边新增一层可独立演进的 Memory Service。**

### 13.2 第一阶段价值
第一阶段只做三件事：

1. 导入历史故障
2. 沉淀为结构化案例记忆
3. 在 explore / plan / output 阶段提供相似案例和建议动作

### 13.3 为什么值得做
- 缩短 MTTR
- 放大专家经验
- 提高 plan 命中率
- 报告自动引用历史案例
- 不影响现有主链路

### 13.4 为什么现在能做
- 已有 Java 多智能体骨架
- 已有 ES 向量 RAG 能力
- GDB 已明确可用
- 只需要新做一个独立 `memory-service`

---

## 14. 三阶段迭代路线图

### Phase 1：Memory MVP
- 历史故障导入
- `case_card`
- `pattern_cluster`
- ES 检索
- GDB 关系
- Java 集成
- feedback 回写

### Phase 2：Memory Consolidation
- 去重合并
- 模式强化
- 弱边降权
- Action template 自动抽取
- 人工审核回写

### Phase 3：Always-On Memory Agent
- 24h 后台整理
- strengthen / forget / link
- 工作记忆与长期记忆更强联动
- execute / elevate 专属 memory view
- 图谱在线增强

---

## 15. 风险与规避

### 风险 1：把 Memory 做成“另一个 RAG”
**规避**：从第一天就坚持：
- `case_card`
- `pattern_cluster`
- `diagnostic_signal`
- `feedback_record`

不要只做“切块 + embedding + 检索”。

### 风险 2：一上来组件过多
**规避**：第一版只用：
- ES
- GDB
- OSS
- 一个 metadata 库
- 一个 Python service

不要第一版就引 Kafka / Neo4j / Qdrant / Celery 全家桶。

### 风险 3：图谱做成摆设
**规避**：GDB 只先承载对诊断有用的关系：
- case -> pattern
- symptom -> root_cause
- action -> root_cause
- service -> service

### 风险 4：Spring AI Memory 和 Diagnostic Memory 混淆
**规避**：Spring AI chat memory 只服务会话上下文；真正的长期诊断记忆独立出去。

---

## 16. 最终拍板建议

### 核心架构
- Java：Spring AI Alibaba 多智能体主流程
- Python：独立 `memory-service`

### 存储
- ES：向量 + 文本检索
- GDB：图关系
- OSS：原始报告
- metadata DB：结构化元数据与反馈

### 业务对象
- `incident_raw`
- `incident_snapshot`
- `case_card`
- `pattern_cluster`
- `action_template`
- `memory_edge`
- `feedback_record`
- `diagnostic_signal`

### 第一版能力
- 导入历史故障
- 相似案例召回
- 模式命中
- 图关系补充
- `diagnostic_signal` 输出
- feedback 回写

### mem0 的角色
- 可以参考
- 可以局部借用
- 但不作为最终业务内核

---

## 17. 现在就可以执行的动作清单

### 今天拍板
1. 确认 `memory-service` 独立建设
2. 确认第一版只接 ES + GDB + OSS
3. 确认对象模型
4. 确认 4 个 OpenAPI
5. 确认 Java 侧 `MemoryGateway` 接口

### 这周开工
1. 完成 ingest
2. 完成 search
3. 完成 context
4. 完成 feedback
5. 打通 explore / plan / output

---

## 18. 附：一句话版本

> Metagod Memory 第一阶段不追求全量 AI-native Brain，而是在现有 Spring AI Alibaba 多智能体链路旁边增加一个独立 Memory Service；该服务基于 ES 做检索、基于阿里云 GDB 做关系增强、基于 OSS 存原始故障，先沉淀案例、模式、动作和反馈四类核心记忆对象，在 explore / plan / output 阶段提供结构化诊断上下文，并通过反馈回写持续增强长期记忆。
