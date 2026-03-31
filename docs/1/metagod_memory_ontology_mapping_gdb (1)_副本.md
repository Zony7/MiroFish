# Metagod Memory：轻本体定义 + 对象映射表 + GDB 点边模型

## 0. 文档目的

这份文档不是再讲一遍产品背景，而是把 **Metagod Memory** 往工程落地层继续推进，重点解决下面四个问题：

1. Metagod 的 **MVP 轻本体（Lightweight Fault Ontology）** 应该长什么样
2. 本体层如何映射到 **工程对象模型（Memory Object Model）**
3. 工程对象如何进一步映射到 **阿里云 GDB 的点边模型**
4. 多智能体流程 `explore / plan / execute / elevate / output` 应该分别消费什么样的 **Memory View**

这份文档的定位是：

- 作为 Memory Service 的语义底座设计说明
- 作为 GDB 图模型设计输入
- 作为后续数据表、OpenAPI、检索与推理服务的基础参考

---

# 1. 设计原则

## 1.1 不追求“大而全本体”，先做 MVP 轻本体

Metagod 当前阶段的数据基础，主要还是 **历史故障**。虽然未来还会接入：

- 工单
- 舆情
- 变更
- 运行日志
- Trace
- CMDB / 拓扑

但在 MVP 阶段，不能一开始就建设一个过于庞大的故障领域本体，否则会出现：

- 语义层很美，但工程难以落地
- 实体很多，但实际数据填不满
- 图模型复杂，但诊断收益不明显
- 项目边界迅速失控

所以这里采用的策略是：

> **先定义一个可演进的轻本体（MVP Lightweight Ontology），先让系统能稳定地表达“历史故障记忆 + 新故障诊断”这件事。**

## 1.2 本体、记忆对象、运行态对象必须分层

Metagod 的核心设计不能把下面几层混成一个东西：

### 本体层（Ontology Layer）
回答的是：
- 世界里有什么对象
- 对象之间有什么关系
- 系统可以执行什么动作

### 记忆对象层（Memory Object Layer）
回答的是：
- 这些语义对象以什么结构存储
- 如何被检索、聚类、回写
- 如何为上层 agent 消费

### 运行态层（Working / Session Layer）
回答的是：
- 当前这次故障的已知事实是什么
- 当前 hypothesis 有哪些
- 缺失证据是什么
- 下一步该做什么

### 输出协议层（Diagnostic Output Layer）
回答的是：
- 给上层多智能体返回什么结构化诊断结果
- 前端如何展示
- 报告如何组织

简单说：

> **本体不是工程对象；工程对象也不是会话状态；会话状态也不是最终输出。**

## 1.3 采用“自顶向下 + 自底向上”混合建模

Metagod 不适合只靠其中一种方式建模。

### 自顶向下（Top-down）
先由领域专家与系统设计者定义一套稳定的骨架：
- 实体类型
- 关系类型
- 动作类型

### 自底向上（Bottom-up）
再从真实历史故障、复盘、Runbook、工单摘要里不断抽取：
- 新症状表达
- 新错误码别名
- 新动作模板
- 新关系边
- 新模式簇

因此：

> **Ontology 先定骨架，Memory 再用真实故障数据去填充、修正和增强。**

---

# 2. MVP 轻本体定义

## 2.1 本体设计目标

MVP 本体的目标不是覆盖整个阿里云稳定性世界，而是能支撑以下核心链路：

1. 历史故障 -> 结构化案例
2. 历史案例 -> 模式归纳
3. 新故障 -> 检索相似案例 / 模式
4. 案例 / 模式 -> 生成建议动作
5. 结果 -> 回写 feedback / 强化 pattern / 建图关系

## 2.2 对象层（Object Types）

建议 MVP 阶段先定义 10 类核心对象。

### 1. Incident
表示一次故障事件或故障实例。

关键语义：
- 事件主体
- 故障发生的容器
- 后续 case_card 的事实来源

建议属性：
- incident_id
- title
- summary
- severity
- status
- start_time
- end_time
- source

---

### 2. Service
表示服务、系统模块、应用单元。

关键语义：
- 故障通常归属到某个服务
- 服务之间存在依赖关系
- 服务是很多诊断推理的基础锚点

建议属性：
- service_id
- service_name
- domain
- owner_team
- criticality

---

### 3. Symptom
表示可观察到的现象。

例如：
- 5xx 激增
- RT 抬升
- 下游超时
- CPU 飙高
- Redis 命中率下降

建议属性：
- symptom_id
- symptom_name
- category
- normalized_form

---

### 4. ErrorCode
表示错误码、异常码、告警代码、关键日志异常标识。

建议属性：
- error_code_id
- code
- vendor
- canonical_name
- aliases

---

### 5. Evidence
表示具体证据。

它比 symptom 更细，强调“证据片段”。

例如：
- 发布后 3 分钟开始异常
- DB 连接数在 10:02 突增
- 错误日志中出现 `connection pool exhausted`

建议属性：
- evidence_id
- evidence_type
- content
- source
- timestamp
- confidence

---

### 6. RootCause
表示根因或根因候选。

例如：
- 连接池参数错误
- 配置变更回滚失败
- 下游 Redis 抖动

建议属性：
- root_cause_id
- name
- category
- canonical_form

---

### 7. Action
表示诊断动作、验证动作、缓解动作、修复动作。

例如：
- 检查最近 2h 发布记录
- 对比配置差异
- 回滚发布
- 重启连接池

建议属性：
- action_id
- action_name
- action_type
- risk_level
- template_ref

---

### 8. ChangeEvent
表示发布、配置变更、扩缩容等变更事件。

建议属性：
- change_id
- change_type
- target_service
- operator
- timestamp
- summary

---

### 9. ImpactScope
表示受影响范围。

例如：
- 下单链路
- 支付前置检查
- 华东 region

建议属性：
- impact_id
- scope_type
- scope_name
- business_priority

---

### 10. Team
表示责任团队、值班团队、升级对象。

建议属性：
- team_id
- team_name
- responsibility_scope
- escalation_level

---

## 2.3 关系层（Relation Types）

MVP 阶段建议先定义 9 类关系。

### 1. `occurs_on`
Incident -> Service

表示故障发生在某个服务上。

### 2. `has_symptom`
Incident -> Symptom

表示某次故障表现出某种症状。

### 3. `has_error_code`
Incident -> ErrorCode

表示某次故障关联某类错误码。

### 4. `supported_by`
RootCause -> Evidence

表示某个根因假设被某些证据支持。

### 5. `contradicted_by`
RootCause -> Evidence

表示某个根因假设被某些证据削弱或反驳。

### 6. `triggered_by`
Incident -> ChangeEvent

表示故障可能由变更触发。

### 7. `resolved_by`
Incident -> Action

表示某个动作最终解决或缓解了故障。

### 8. `impacts`
Incident -> ImpactScope

表示某次故障影响到了哪些范围。

### 9. `owned_by`
Service -> Team

表示某服务归属于哪个团队。

---

## 2.4 动作层（Action Types）

MVP 阶段建议先收敛成 6 个动作类型。

### 1. `check_logs`
检查日志

### 2. `compare_config`
比对配置

### 3. `inspect_change`
检查变更

### 4. `verify_dependency`
验证依赖项

### 5. `rollback_candidate_change`
回滚候选变更

### 6. `validate_recovery`
验证恢复结果

---

# 3. 从本体到工程对象：映射关系

## 3.1 为什么要有工程对象模型

本体解决的是语义一致性问题，但并不能直接作为工程系统的 API、表结构或检索载体。

为了让 Metagod 真的可实现，我们还需要定义一层：

> **Memory Object Model**

这一层要回答：
- 存什么
- 怎么存
- 怎么查
- 怎么回写
- 怎么给 agent 用

## 3.2 工程对象列表

MVP 阶段建议保留下面 7 个核心工程对象：

- `incident_snapshot`
- `case_card`
- `pattern_cluster`
- `action_template`
- `memory_edge`
- `feedback_record`
- `diagnostic_signal`

下面逐个解释。

---

## 3.3 `incident_snapshot`

### 定位
当前故障输入协议。

### 它不是本体本身
它是把本体中的多个对象临时组装成一个“当前故障快照”。

### 典型映射
- Incident
- Service
- Symptom
- ErrorCode
- Evidence
- ChangeEvent
- ImpactScope
- TimeWindow

### 典型字段
```json
{
  "incident_id": "live_001",
  "service": "order-service",
  "symptoms": ["5xx 激增", "RT 抬升"],
  "error_codes": ["HTTP_500"],
  "evidence": ["发布后 3 分钟开始异常"],
  "recent_changes": ["deploy_123"],
  "impact_scope": ["下单链路"],
  "time_window": {
    "start": "2026-03-30T10:00:00Z",
    "end": "2026-03-30T10:15:00Z"
  },
  "excluded_items": ["网关无异常"]
}
```

### 作用
- 是 `/memory/search` 的输入
- 是 `/memory/context` 的输入
- 是 multi-agent 当前故障认知的标准化协议

---

## 3.4 `case_card`

### 定位
历史故障案例的记忆化摘要。

### 它不是原始 Incident
而是“可检索、可比较、可复用”的案例对象。

### 典型映射
- Incident
- Service
- Symptom
- ErrorCode
- RootCause
- Action
- ImpactScope

### 典型字段
```json
{
  "case_id": "case_001",
  "title": "订单服务 5xx 激增",
  "service": "order-service",
  "severity": "P1",
  "symptoms": ["5xx 激增", "RT 抬升"],
  "error_codes": ["HTTP_500", "DB_TIMEOUT"],
  "root_cause": "连接池参数错误",
  "mitigation_actions": ["回滚发布", "重启连接池"],
  "impact_scope": ["下单链路"],
  "time_window": {
    "start": "2026-03-30T09:30:00Z",
    "end": "2026-03-30T10:20:00Z"
  }
}
```

### 作用
- 是长期 Case Memory 的基本单元
- 用于 similarity search
- 用于前端记忆中心的案例卡片展示

---

## 3.5 `pattern_cluster`

### 定位
多个案例归纳出的模式对象。

### 它不是原始本体实体
而是归纳层产物。

### 典型映射
- 多个 Incident / Symptom / RootCause / Action 的聚类

### 典型字段
```json
{
  "pattern_id": "pattern_001",
  "name": "发布后连接池异常模式",
  "symptom_pattern": ["RT 抬升", "5xx 增加", "DB timeout"],
  "root_cause_candidates": ["连接池参数错误", "数据库连接泄露"],
  "typical_actions": ["检查发布变更", "回滚配置", "检查连接池指标"],
  "support_cases": ["case_001", "case_002"]
}
```

### 作用
- 支持 plan 阶段
- 支持模式命中
- 支持相似问题归纳

---

## 3.6 `action_template`

### 定位
本体中 Action 的模板化、可执行化表达。

### 典型字段
```json
{
  "action_id": "act_001",
  "name": "检查最近 2h 发布记录",
  "action_type": "inspect_change",
  "steps": [
    "查询最近 2h 发布记录",
    "比对配置差异",
    "确认关键参数变更"
  ],
  "risk_level": "low"
}
```

### 作用
- plan / execute 阶段消费
- 作为 runbook / action memory 的核心载体

---

## 3.7 `memory_edge`

### 定位
关系层的工程化存储对象。

### 本质
就是把 ontology relation 映射成图数据库边或边表记录。

### 典型字段
```json
{
  "edge_id": "edge_001",
  "source_type": "case",
  "source_id": "case_001",
  "target_type": "pattern",
  "target_id": "pattern_001",
  "relation": "belongs_to_pattern",
  "weight": 0.91
}
```

### 作用
- 写入 GDB
- 支持轻图谱
- 支持 graph augmentation

---

## 3.8 `feedback_record`

### 定位
诊断结果的反馈闭环对象。

### 它不属于本体本身
而属于系统学习与强化层。

### 典型字段
```json
{
  "feedback_id": "fb_001",
  "incident_id": "live_001",
  "accepted": true,
  "final_root_cause": "连接池参数错误",
  "effective_actions": ["回滚发布"],
  "operator_comment": "Top1 命中"
}
```

### 作用
- pattern 强化
- case 权重修正
- action 有效性统计

---

## 3.9 `diagnostic_signal`

### 定位
Memory Service 输出给上层多智能体与 UI 的标准协议。

### 它不是记忆对象，而是推理输出对象

### 典型字段
```json
{
  "summary": "更像发布后连接池异常模式",
  "top_hypotheses": [
    {"name": "连接池参数错误", "confidence": 0.82},
    {"name": "数据库连接泄露", "confidence": 0.61}
  ],
  "supporting_evidence": ["异常开始时间与发布窗口一致"],
  "contradicting_evidence": ["网关层无异常"],
  "missing_evidence": ["连接池活跃连接数"],
  "recommended_checks": ["检查最近 2h 发布记录"],
  "similar_cases": ["case_001", "case_002"],
  "pattern_cluster": ["pattern_001"]
}
```

### 作用
- explore / plan / output 消费
- 前端诊断工作台消费
- 报告生成消费

---

# 4. Ontology -> Memory Object 映射表

## 4.1 总览映射

| 本体对象 / 关系 | 工程对象 | 说明 |
|---|---|---|
| Incident | incident_snapshot / case_card | 当前故障输入、历史故障案例 |
| Service | incident_snapshot / case_card / memory_edge | 故障归属与依赖锚点 |
| Symptom | incident_snapshot / case_card / pattern_cluster | 症状既是输入，也是模式归纳材料 |
| ErrorCode | incident_snapshot / case_card / pattern_cluster | 错误码常用于过滤与模式归一 |
| Evidence | incident_snapshot / diagnostic_signal | 当前证据与输出证据都要表达 |
| RootCause | case_card / pattern_cluster / diagnostic_signal | 历史根因与候选根因都需要表达 |
| Action | action_template / case_card / diagnostic_signal | 既有模板，也有案例中实际动作 |
| ChangeEvent | incident_snapshot / memory_edge | 当前输入 + 图关系增强 |
| ImpactScope | incident_snapshot / case_card | 影响范围表达 |
| Team | memory_edge | 服务-团队归属、升级路径关系 |
| Relation | memory_edge | 统一图关系承载 |

---

# 5. GDB 点边模型设计

## 5.1 设计原则

GDB 在这里不是拿来做“炫图谱”，而是解决三类问题：

1. **关系存储**：把 case/pattern/action/service/root_cause 的关联固化
2. **关系增强**：在检索后补充图上下文
3. **可视化表达**：给前端 Memory Graph 做轻量关系展示

因此，GDB 的点边模型必须围绕“诊断有用关系”设计，而不是把所有信息都图化。

---

## 5.2 顶点（Vertices）设计

MVP 阶段建议先落 6 类顶点。

### 1. `Case`
代表一个 `case_card`

关键属性：
- case_id
- title
- service
- severity
- root_cause

### 2. `Pattern`
代表一个 `pattern_cluster`

关键属性：
- pattern_id
- name
- confidence

### 3. `Service`
代表服务对象

关键属性：
- service_id
- service_name
- owner_team

### 4. `Symptom`
代表症状节点

关键属性：
- symptom_id
- symptom_name
- normalized_form

### 5. `RootCause`
代表根因节点

关键属性：
- root_cause_id
- name
- category

### 6. `Action`
代表动作模板或关键动作

关键属性：
- action_id
- name
- action_type
- risk_level

> 说明：
> ChangeEvent / Team 可以先在 metadata 存，等第二阶段再扩展成图顶点。

---

## 5.3 边（Edges）设计

MVP 阶段建议先落 8 类边。

### 1. `case_belongs_to_pattern`
Case -> Pattern

表示案例归属某模式。

### 2. `case_has_symptom`
Case -> Symptom

表示案例表现出某症状。

### 3. `case_has_root_cause`
Case -> RootCause

表示案例最终归因到某根因。

### 4. `case_resolved_by_action`
Case -> Action

表示案例被某动作解决或缓解。

### 5. `service_exhibits_symptom`
Service -> Symptom

表示某服务常见某类症状。

### 6. `symptom_suggests_root_cause`
Symptom -> RootCause

表示症状和根因之间的倾向关系。

### 7. `root_cause_resolved_by_action`
RootCause -> Action

表示某根因通常由某类动作处理。

### 8. `service_depends_on_service`
Service -> Service

表示服务依赖关系。

---

## 5.4 GDB 存储示例

### 顶点示意
```json
{
  "label": "Case",
  "id": "case_001",
  "properties": {
    "title": "订单服务 5xx 激增",
    "service": "order-service",
    "severity": "P1"
  }
}
```

```json
{
  "label": "Pattern",
  "id": "pattern_001",
  "properties": {
    "name": "发布后连接池异常模式",
    "confidence": 0.82
  }
}
```

### 边示意
```json
{
  "label": "case_belongs_to_pattern",
  "from": "case_001",
  "to": "pattern_001",
  "properties": {
    "weight": 0.91,
    "source": "consolidation_job"
  }
}
```

```json
{
  "label": "symptom_suggests_root_cause",
  "from": "symptom_5xx_spike",
  "to": "root_cause_connection_pool_misconfig",
  "properties": {
    "weight": 0.73,
    "evidence_count": 18
  }
}
```

---

# 6. Memory View：多智能体阶段视图

## 6.1 为什么要定义视图层

长期记忆是共享的，但不同 agent 阶段关心的信息并不相同。

所以不能把 Memory Service 简单做成：
- 给谁都返回同一坨案例和图关系

而要做成：
- **同一套长期记忆底座，按阶段提供不同视图**

---

## 6.2 `explore_view`

### 目标
帮助系统快速“理解当前故障像什么”。

### 主要消费对象
- 相似案例
- 高频症状模式
- 关键证据入口

### 返回建议
- top similar cases
- top symptom patterns
- possible initial hypotheses
- missing evidence hints

### 典型返回
```json
{
  "similar_cases": ["case_001", "case_009"],
  "patterns": ["pattern_001"],
  "initial_hypotheses": ["连接池参数错误"],
  "missing_evidence": ["连接池活跃连接数"]
}
```

---

## 6.3 `plan_view`

### 目标
帮助系统决定下一步排查路径。

### 主要消费对象
- pattern_cluster
- action_template
- root_cause 倾向关系

### 返回建议
- recommended checks
- candidate action templates
- risk hints
- common plan sequence

---

## 6.4 `execute_view`

### 目标
帮助执行动作时规避风险并提升成功率。

### 主要消费对象
- action_template
- case 中的有效动作
- root_cause -> action 关系

### 返回建议
- runbook snippets
- preconditions
- risk warnings
- validation steps

---

## 6.5 `elevate_view`

### 目标
帮助升级和拉人。

### 主要消费对象
- service -> team 关系
- 历史升级路径
- 责任边界信息

### 返回建议
- owner team
- escalation hints
- related services

> MVP 阶段如果团队信息不足，可以先弱化这部分。

---

## 6.6 `output_view`

### 目标
帮助生成结构化诊断输出。

### 主要消费对象
- similar cases
- evidence ordering
- report template hints
- final hypothesis ranking

### 返回建议
- summary
- case references
- key evidence
- recommended actions
- uncertainty notes

---

# 7. 工作记忆（Working Memory）设计

## 7.1 为什么单独设计

工作记忆不是长期记忆。

长期记忆存的是：
- 可复用的诊断知识
- 稳定的案例和模式
- 强语义对象

工作记忆存的是：
- 当前会话状态
- 临时 hypothesis
- 中间证据
- 已排除项
- 下一步动作

## 7.2 建议结构

```json
{
  "session_id": "sess_001",
  "incident_id": "live_001",
  "facts": [
    "发布后 3 分钟开始异常",
    "网关未见同步异常"
  ],
  "hypotheses": [
    {"name": "连接池参数错误", "confidence": 0.82},
    {"name": "数据库连接泄露", "confidence": 0.61}
  ],
  "contradictions": [
    "网关层正常，说明故障可能更偏服务内部"
  ],
  "missing_evidence": [
    "连接池活跃连接数"
  ],
  "next_actions": [
    "检查最近 2h 发布记录"
  ]
}
```

## 7.3 和长期记忆的关系

### 工作记忆 -> 长期记忆
不是直接全量写入。

### 必须经过 consolidation
只把这些内容升级到长期记忆：
- 证实过的根因
- 有效动作
- 稳定模式
- 高价值反馈

---

# 8. 对话信息要不要长期存

## 8.1 正确答案

不是“不存”，而是：

> **不是所有对话都配进入长期记忆。**

## 8.2 什么不进长期记忆

以下内容大多数属于 Working Memory：
- 中间探索讨论
- 临时 hypothesis
- 一次性工具返回摘要
- 尚未验证的猜测
- agent 间短暂协作上下文

## 8.3 什么可以进入长期记忆

对话里提炼出的这些内容，应该升级为长期记忆对象：
- 最终根因
- 有效动作
- 失败动作
- 模式模板
- 风险规则
- 报告模板片段

所以，长期记忆不是“存所有聊天记录”，而是“存经过整理和验证的知识”。

---

# 9. OpenAPI 与对象层关系

## 9.1 `POST /ingest/incidents`
输入：原始故障文件 / 文本
输出：
- incident_raw
- case_card preview
- memory_edge seeds

## 9.2 `POST /memory/search`
输入：incident_snapshot
输出：
- similar case_cards
- matched pattern_clusters
- graph relations

## 9.3 `POST /memory/context`
输入：incident_snapshot + stage
输出：
- stage-specific memory view

## 9.4 `POST /memory/feedback`
输入：
- final diagnosis
- operator feedback
输出：
- feedback_record
- pattern / case reinforcement result

---

# 10. 实施建议

## 10.1 第一步先定轻本体

先定：
- 10 个对象
- 9 个关系
- 6 个动作

不要一开始做大而全 ontology。

## 10.2 第二步再定工程对象

先把 ontology 映射到：
- incident_snapshot
- case_card
- pattern_cluster
- action_template
- memory_edge
- feedback_record
- diagnostic_signal

## 10.3 第三步做 GDB 点边模型

只把“对诊断有帮助”的点边先落进图，不要把所有字段都图化。

## 10.4 第四步做多智能体视图

在 explore / plan / execute / elevate / output 五个阶段分别定义 view，而不是统一返回一坨 memory。

---

# 11. 最终结论

## 11.1 这份对象列表不是本体本身

下面这些：
- incident_snapshot
- case_card
- pattern_cluster
- action_template
- memory_edge
- feedback_record
- diagnostic_signal

**不是本体本身**，而是：

> **本体驱动下的工程对象模型**

## 11.2 本体真正解决的是语义一致性

也就是：
- 世界里有什么
- 它们怎么连接
- 系统能做什么动作

## 11.3 工程对象真正解决的是系统落地

也就是：
- 存什么
- 查什么
- 回写什么
- 前端展示什么
- 多智能体怎么消费

## 11.4 Metagod 最合理的做法

> **先做轻本体，再映射工程对象，再映射到 GDB 点边模型，最后为多智能体提供分阶段 memory 视图。**

这条路线最稳，也最适合当前 Metagod 的阶段和你现有的技术栈约束。
