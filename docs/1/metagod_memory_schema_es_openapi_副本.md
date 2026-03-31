# Metagod Memory：数据表设计 + ES 索引设计 + OpenAPI 详细字段定义

## 1. 文档目标

本文档用于把 `Metagod Memory MVP` 落到可开发、可联调、可评审的工程层。

本文档重点回答 3 个问题：

1. Memory Service 需要哪些核心数据表
2. Elasticsearch 应该如何设计索引与检索字段
3. OpenAPI 应该如何定义，才能让 Java 主流程稳定接入

本文档默认前提：

- 现有多智能体主流程仍由 `Spring AI Alibaba` 承担
- Memory 独立为一个 `Python + FastAPI` 服务
- 向量 / 混合检索继续使用现有 `ES` 能力
- 图关系统一落在阿里云 `GDB`
- 原始文件落在 `OSS`
- 本文档只覆盖 **MVP 第一阶段 + 可演进设计**

---

## 2. 总体分层

```mermaid
flowchart LR
    A[Java Multi-Agent Orchestration] --> B[Memory Gateway]
    B --> C[Python Memory Service]

    C --> D[Metadata DB]
    C --> E[Elasticsearch]
    C --> F[Alibaba Cloud GDB]
    C --> G[OSS]
    C --> H[Background Jobs]
```

### 2.1 各层职责

#### Java Multi-Agent Orchestration
负责：
- `explore -> plan -> execute -> elevate -> output` 主流程
- tool routing
- prompt orchestration
- UI / workflow 集成

#### Python Memory Service
负责：
- 历史故障导入
- 结构化抽取
- case / pattern / action / feedback 管理
- 检索与重排
- 关系写入 GDB
- 对 Java 提供统一 OpenAPI

#### Metadata DB
负责：
- 结构化对象元数据
- 状态流转
- 人工审核结果
- 反馈闭环
- job 状态

#### Elasticsearch
负责：
- 文本检索
- 向量检索
- hybrid retrieval
- metadata filter

#### GDB
负责：
- 关系存储
- graph context augmentation
- 轻量多跳扩展

#### OSS
负责：
- 原始故障报告
- 解析中间产物
- 导入归档

---

## 3. 核心对象到存储的映射

| 对象 | Metadata DB | ES | GDB | OSS |
|---|---|---|---|---|
| `incident_raw` | 主表 | 否 | 否 | 原始文件 |
| `case_card` | 主表 | 主索引 | 作为 Vertex | 否 |
| `pattern_cluster` | 主表 | 主索引 | 作为 Vertex | 否 |
| `action_template` | 主表 | 可选索引 | 作为 Vertex | 否 |
| `memory_edge` | 引用/日志 | 否 | 主存储 | 否 |
| `feedback_record` | 主表 | 否 | 可选映射 | 否 |
| `incident_snapshot` | 临时/可缓存 | 查询输入 | 可触发扩展查询 | 否 |
| `diagnostic_signal` | 可审计落表 | 否 | 否 | 可归档 |

---

## 4. Metadata DB 详细设计

> 建议数据库：PostgreSQL / MySQL 任意一套你们熟悉的关系库即可。
>
> 如果已经有统一元数据库，更推荐直接复用。

---

## 4.1 表：incident_raw

用于记录原始故障报告与导入状态。

### 字段定义

| 字段 | 类型 | 必填 | 说明 |
|---|---|---:|---|
| `id` | bigint | 是 | 主键 |
| `incident_id` | varchar(64) | 是 | 业务唯一 ID |
| `title` | varchar(512) | 否 | 原始标题 |
| `source_type` | varchar(32) | 是 | `upload/manual/api/batch` |
| `source_ref` | varchar(256) | 否 | 来源引用，如外部工单号 |
| `oss_url` | varchar(1024) | 是 | 原始文件 OSS 地址 |
| `file_type` | varchar(32) | 否 | `md/pdf/docx/json/txt` |
| `content_hash` | varchar(128) | 否 | 用于去重 |
| `parse_status` | varchar(32) | 是 | `pending/success/failed/review_required` |
| `parse_error` | text | 否 | 解析失败信息 |
| `created_by` | varchar(128) | 否 | 上传人 |
| `created_at` | timestamp | 是 | 创建时间 |
| `updated_at` | timestamp | 是 | 更新时间 |

### 建议索引

- unique index on `incident_id`
- index on `parse_status`
- index on `content_hash`
- index on `created_at`

---

## 4.2 表：case_card

这是第一阶段最核心的结构化案例表。

### 字段定义

| 字段 | 类型 | 必填 | 说明 |
|---|---|---:|---|
| `id` | bigint | 是 | 主键 |
| `case_id` | varchar(64) | 是 | 业务唯一 ID |
| `incident_id` | varchar(64) | 是 | 对应 `incident_raw.incident_id` |
| `title` | varchar(512) | 是 | 案例标题 |
| `service_name` | varchar(256) | 否 | 主要服务名 |
| `domain_name` | varchar(256) | 否 | 业务域 |
| `severity` | varchar(16) | 否 | `P0/P1/P2/P3/P4` |
| `incident_time_start` | timestamp | 否 | 开始时间 |
| `incident_time_end` | timestamp | 否 | 结束时间 |
| `symptoms_json` | json | 否 | 症状列表 |
| `error_codes_json` | json | 否 | 错误码列表 |
| `impact_scope_json` | json | 否 | 影响范围 |
| `recent_changes_json` | json | 否 | 变更线索 |
| `root_cause_summary` | text | 否 | 根因摘要 |
| `mitigation_actions_json` | json | 否 | 处置动作 |
| `verification_actions_json` | json | 否 | 验证动作 |
| `evidence_summary` | text | 否 | 核心证据摘要 |
| `team_owner` | varchar(256) | 否 | 团队/owner |
| `status` | varchar(32) | 是 | `draft/approved/archived/duplicate` |
| `review_status` | varchar(32) | 是 | `auto/manual_approved/manual_rejected` |
| `es_doc_id` | varchar(128) | 否 | ES 文档 ID |
| `version` | int | 是 | 版本号 |
| `created_at` | timestamp | 是 | 创建时间 |
| `updated_at` | timestamp | 是 | 更新时间 |

### 建议索引

- unique index on `case_id`
- index on `incident_id`
- index on `service_name`
- index on `severity`
- index on `status`
- index on `review_status`
- index on `incident_time_start`

---

## 4.3 表：pattern_cluster

用于沉淀多个案例归纳得到的模式簇。

### 字段定义

| 字段 | 类型 | 必填 | 说明 |
|---|---|---:|---|
| `id` | bigint | 是 | 主键 |
| `pattern_id` | varchar(64) | 是 | 业务唯一 ID |
| `name` | varchar(256) | 是 | 模式名 |
| `pattern_type` | varchar(64) | 是 | `symptom/error_code/root_cause/change_risk` |
| `service_scope_json` | json | 否 | 适用服务范围 |
| `symptom_pattern_json` | json | 否 | 症状模式 |
| `error_code_pattern_json` | json | 否 | 错误码模式 |
| `root_cause_candidates_json` | json | 否 | 根因候选 |
| `typical_actions_json` | json | 否 | 典型动作 |
| `support_case_ids_json` | json | 否 | 支撑案例 |
| `confidence_score` | decimal(5,4) | 否 | 置信度 |
| `source_type` | varchar(32) | 是 | `auto/manual/hybrid` |
| `status` | varchar(32) | 是 | `active/weak/archived` |
| `es_doc_id` | varchar(128) | 否 | ES 文档 ID |
| `created_at` | timestamp | 是 | 创建时间 |
| `updated_at` | timestamp | 是 | 更新时间 |

### 建议索引

- unique index on `pattern_id`
- index on `pattern_type`
- index on `status`
- index on `confidence_score`

---

## 4.4 表：action_template

用于描述验证动作 / 缓解动作 / runbook 模板。

### 字段定义

| 字段 | 类型 | 必填 | 说明 |
|---|---|---:|---|
| `id` | bigint | 是 | 主键 |
| `action_id` | varchar(64) | 是 | 业务唯一 ID |
| `name` | varchar(256) | 是 | 动作名 |
| `action_category` | varchar(64) | 是 | `verification/mitigation/runbook/escalation` |
| `description` | text | 否 | 动作说明 |
| `steps_json` | json | 否 | 动作步骤 |
| `preconditions_json` | json | 否 | 前置条件 |
| `risk_level` | varchar(16) | 否 | `low/medium/high` |
| `applicable_patterns_json` | json | 否 | 适配模式 |
| `team_scope_json` | json | 否 | 团队范围 |
| `status` | varchar(32) | 是 | `active/deprecated` |
| `es_doc_id` | varchar(128) | 否 | ES 文档 ID |
| `created_at` | timestamp | 是 | 创建时间 |
| `updated_at` | timestamp | 是 | 更新时间 |

---

## 4.5 表：feedback_record

用于记录人机反馈闭环。

### 字段定义

| 字段 | 类型 | 必填 | 说明 |
|---|---|---:|---|
| `id` | bigint | 是 | 主键 |
| `feedback_id` | varchar(64) | 是 | 业务唯一 ID |
| `live_incident_id` | varchar(64) | 是 | 在线故障 ID |
| `linked_case_id` | varchar(64) | 否 | 命中案例 |
| `linked_pattern_id` | varchar(64) | 否 | 命中模式 |
| `accepted` | boolean | 是 | 是否采纳 |
| `final_root_cause` | text | 否 | 最终根因 |
| `effective_actions_json` | json | 否 | 生效动作 |
| `rejected_hypotheses_json` | json | 否 | 被驳回假设 |
| `operator_comment` | text | 否 | 操作人备注 |
| `feedback_source` | varchar(32) | 是 | `human/system/postmortem` |
| `created_at` | timestamp | 是 | 创建时间 |

### 建议索引

- unique index on `feedback_id`
- index on `live_incident_id`
- index on `linked_case_id`
- index on `linked_pattern_id`
- index on `accepted`

---

## 4.6 表：diagnostic_signal_log

用于审计 Memory Service 输出给主流程的诊断信号。

### 字段定义

| 字段 | 类型 | 必填 | 说明 |
|---|---|---:|---|
| `id` | bigint | 是 | 主键 |
| `signal_id` | varchar(64) | 是 | 业务唯一 ID |
| `live_incident_id` | varchar(64) | 是 | 在线故障 ID |
| `stage` | varchar(32) | 是 | `explore/plan/execute/elevate/output` |
| `summary` | text | 否 | 摘要 |
| `top_hypotheses_json` | json | 否 | 候选根因 |
| `supporting_evidence_json` | json | 否 | 支撑证据 |
| `contradicting_evidence_json` | json | 否 | 反证 |
| `missing_evidence_json` | json | 否 | 缺失证据 |
| `recommended_checks_json` | json | 否 | 推荐检查项 |
| `similar_cases_json` | json | 否 | 相似案例 |
| `pattern_cluster_json` | json | 否 | 模式簇 |
| `created_at` | timestamp | 是 | 创建时间 |

---

## 4.7 表：consolidation_job

用于跟踪后台整理任务。

### 字段定义

| 字段 | 类型 | 必填 | 说明 |
|---|---|---:|---|
| `id` | bigint | 是 | 主键 |
| `job_id` | varchar(64) | 是 | 业务唯一 ID |
| `job_type` | varchar(64) | 是 | `parse/cluster/link/decay/merge/reindex` |
| `target_scope` | varchar(64) | 否 | `incident/case/pattern/action` |
| `target_ref` | varchar(128) | 否 | 目标对象 |
| `status` | varchar(32) | 是 | `pending/running/success/failed` |
| `job_payload` | json | 否 | 任务参数 |
| `result_summary` | text | 否 | 结果摘要 |
| `error_message` | text | 否 | 错误信息 |
| `created_at` | timestamp | 是 | 创建时间 |
| `updated_at` | timestamp | 是 | 更新时间 |

---

## 5. Elasticsearch 索引设计

## 5.1 设计原则

1. **结构化字段和检索字段都要有**
2. **优先服务 case / pattern 检索**
3. **MVP 阶段不追求索引过细**
4. **向量检索是补召回，不是唯一检索**
5. **检索主干是 keyword + metadata + vector + rerank**

---

## 5.2 核心索引一：`metagod_case_memory`

用于存储 `case_card` 的检索文档。

### 建议 mapping（示意）

```json
{
  "mappings": {
    "properties": {
      "case_id": { "type": "keyword" },
      "incident_id": { "type": "keyword" },
      "title": { "type": "text", "analyzer": "ik_max_word" },
      "service_name": { "type": "keyword" },
      "domain_name": { "type": "keyword" },
      "severity": { "type": "keyword" },
      "symptoms": { "type": "keyword" },
      "symptom_text": { "type": "text", "analyzer": "ik_max_word" },
      "error_codes": { "type": "keyword" },
      "impact_scope": { "type": "keyword" },
      "recent_changes": { "type": "keyword" },
      "root_cause_summary": { "type": "text", "analyzer": "ik_max_word" },
      "mitigation_actions": { "type": "text", "analyzer": "ik_max_word" },
      "verification_actions": { "type": "text", "analyzer": "ik_max_word" },
      "evidence_summary": { "type": "text", "analyzer": "ik_max_word" },
      "team_owner": { "type": "keyword" },
      "incident_time_start": { "type": "date" },
      "incident_time_end": { "type": "date" },
      "status": { "type": "keyword" },
      "embedding": {
        "type": "dense_vector",
        "dims": 1536,
        "index": true,
        "similarity": "cosine"
      },
      "created_at": { "type": "date" },
      "updated_at": { "type": "date" }
    }
  }
}
```

> `dims` 取决于你实际 embedding 模型。

### 检索用途

- 相似案例召回
- 按 service / severity / error_code 过滤
- 输入 `incident_snapshot` 做 hybrid search

---

## 5.3 核心索引二：`metagod_pattern_memory`

用于模式簇检索。

### 建议字段

| 字段 | 类型 | 说明 |
|---|---|---|
| `pattern_id` | keyword | 模式 ID |
| `name` | text | 模式名 |
| `pattern_type` | keyword | 模式类别 |
| `service_scope` | keyword[] | 服务范围 |
| `symptom_pattern` | keyword[] | 症状模式 |
| `error_code_pattern` | keyword[] | 错误码模式 |
| `root_cause_candidates` | text | 根因候选 |
| `typical_actions` | text | 典型动作 |
| `confidence_score` | float | 模式置信度 |
| `embedding` | dense_vector | 语义向量 |

### 检索用途

- 症状模式匹配
- plan 阶段高命中模板召回
- 输出阶段模式解释

---

## 5.4 可选索引三：`metagod_action_memory`

用于动作模板检索。

如果第一版时间紧，可以先不独立索引，直接用 DB + pattern 反查。

如果要做，则建议包含：

- `action_id`
- `name`
- `action_category`
- `description`
- `steps`
- `preconditions`
- `applicable_patterns`
- `risk_level`
- `embedding`

---

## 5.5 检索策略建议

### Case Search

1. metadata filter
   - service
   - severity
   - error_code
   - time range

2. keyword recall
   - title
   - symptoms
   - root cause
   - actions

3. vector recall
   - `incident_snapshot` -> embedding

4. rerank
   - 业务规则分数
   - feedback 权重

### Pattern Search

1. symptom / error code 精确命中
2. semantic similarity
3. support_case_count / confidence 加权

---

## 6. GDB 点边模型（与 ES/表协作）

> GDB 是关系层，不是主文档层。

## 6.1 Vertex 类型

### `IncidentCase`
- `case_id`
- `title`
- `service_name`
- `severity`

### `Pattern`
- `pattern_id`
- `name`
- `pattern_type`

### `Symptom`
- `symptom_code`
- `display_name`

### `ErrorCode`
- `error_code`
- `display_name`

### `RootCause`
- `root_cause_id`
- `summary`

### `Action`
- `action_id`
- `name`
- `action_category`

### `Service`
- `service_name`
- `domain_name`

### `Team`
- `team_id`
- `team_name`

---

## 6.2 Edge 类型

### `BELONGS_TO_PATTERN`
- `IncidentCase -> Pattern`

### `HAS_SYMPTOM`
- `IncidentCase -> Symptom`

### `HAS_ERROR_CODE`
- `IncidentCase -> ErrorCode`

### `ROOT_CAUSED_BY`
- `IncidentCase -> RootCause`

### `MITIGATED_BY`
- `IncidentCase -> Action`

### `VERIFIED_BY`
- `IncidentCase -> Action`

### `OCCURS_ON`
- `IncidentCase -> Service`

### `OWNED_BY`
- `Service -> Team`

### `SUPPORTS`
- `Symptom -> RootCause`

### `SIMILAR_TO`
- `IncidentCase -> IncidentCase`

---

## 6.3 GDB 主要用途

1. 根据 case 找 pattern / action / root cause
2. 根据 symptom 找常见 root cause
3. 根据 service 找团队 / 上下游关系
4. 给 ES 检索结果补 graph relations

---

## 7. OpenAPI 详细设计

## 7.1 接口总览

| 方法 | 路径 | 说明 |
|---|---|---|
| POST | `/ingest/incidents` | 导入历史故障 |
| POST | `/memory/search` | 相似案例与模式检索 |
| POST | `/memory/context` | 生成阶段上下文 |
| POST | `/memory/feedback` | 回写反馈 |
| GET | `/memory/cases/{case_id}` | 获取案例详情 |
| GET | `/memory/patterns/{pattern_id}` | 获取模式详情 |
| POST | `/memory/reindex` | 触发重建索引（内部） |
| POST | `/memory/consolidate` | 触发整理任务（内部） |

---

## 7.2 `POST /ingest/incidents`

### 作用

导入历史故障报告，完成：
- 原始文件登记
- 文本抽取
- `case_card` 预生成
- 写 ES
- 写 GDB 基础点边

### 请求体

```json
{
  "source_type": "upload",
  "files": [
    {
      "oss_url": "oss://metagod/incidents/2026/03/001.md",
      "file_type": "md"
    }
  ],
  "options": {
    "auto_approve": false,
    "build_pattern_links": true,
    "write_graph": true
  },
  "metadata": {
    "team": "stability",
    "domain": "trade"
  }
}
```

### 响应体

```json
{
  "incident_id": "inc_202603_001",
  "status": "success",
  "parse_status": "review_required",
  "preview": {
    "title": "订单服务 5xx 激增",
    "service_name": "order-service",
    "severity": "P1",
    "symptoms": ["5xx 激增", "RT 抬升"],
    "error_codes": ["HTTP_500", "DB_TIMEOUT"],
    "root_cause_summary": "疑似发布后连接池参数错误",
    "mitigation_actions": ["回滚发布"],
    "impact_scope": ["下单链路"]
  },
  "generated_case_id": "case_001"
}
```

### 错误码

| HTTP | code | 说明 |
|---|---|---|
| 400 | `INVALID_REQUEST` | 参数错误 |
| 409 | `DUPLICATE_CONTENT` | 重复文件 |
| 422 | `PARSE_FAILED` | 解析失败 |
| 500 | `INTERNAL_ERROR` | 内部异常 |

---

## 7.3 `POST /memory/search`

### 作用

给定当前故障快照，返回：
- 相似案例
- 命中模式
- 图关系增强信息

### 请求体

```json
{
  "incident_snapshot": {
    "service_name": "order-service",
    "severity": "P1",
    "symptoms": ["5xx 激增", "RT 上升"],
    "error_codes": ["HTTP_500"],
    "impact_scope": ["下单链路"],
    "recent_changes": ["deploy_123"],
    "evidence": ["发布后 3 分钟出现异常"],
    "excluded_items": ["网关正常"]
  },
  "search_options": {
    "top_k_cases": 5,
    "top_k_patterns": 3,
    "enable_graph_relations": true,
    "enable_rerank": true
  }
}
```

### 响应体

```json
{
  "summary": "更像发布后连接池异常模式",
  "similar_cases": [
    {
      "case_id": "case_123",
      "title": "订单服务发布后连接池异常",
      "score": 0.87,
      "service_name": "order-service",
      "severity": "P1",
      "root_cause_summary": "连接池参数错误"
    }
  ],
  "matched_patterns": [
    {
      "pattern_id": "pattern_22",
      "name": "发布后连接池异常模式",
      "score": 0.82,
      "confidence_score": 0.81
    }
  ],
  "graph_relations": [
    {
      "source": "Symptom:DB_TIMEOUT",
      "relation": "SUPPORTS",
      "target": "RootCause:连接池参数错误"
    }
  ]
}
```

---

## 7.4 `POST /memory/context`

### 作用

给 Java 主流程返回不同阶段需要的 Memory Bundle。

### 请求体

```json
{
  "stage": "plan",
  "incident_snapshot": {
    "service_name": "order-service",
    "symptoms": ["5xx 激增", "RT 上升"],
    "error_codes": ["HTTP_500"],
    "recent_changes": ["deploy_123"]
  }
}
```

### 响应体

```json
{
  "stage": "plan",
  "bundle": {
    "similar_cases": [
      {
        "case_id": "case_123",
        "title": "订单服务发布后连接池异常",
        "score": 0.87
      }
    ],
    "pattern_cluster": [
      {
        "pattern_id": "pattern_22",
        "name": "发布后连接池异常模式",
        "confidence_score": 0.81
      }
    ],
    "recommended_checks": [
      "检查最近 2h 发布记录",
      "核对连接池参数",
      "查看 DB 连接池活跃连接数"
    ],
    "risk_hints": [
      "高峰期回滚需观察连接释放情况"
    ]
  }
}
```

### stage 推荐返回内容

| stage | 返回重点 |
|---|---|
| `explore` | 相似案例、症状模式、初始排查入口 |
| `plan` | 验证动作、plan 模板、根因模式 |
| `execute` | runbook、风险动作、依赖提示 |
| `elevate` | 团队信息、服务 owner、升级路径 |
| `output` | 报告模板、相似案例引用、证据优先级 |

---

## 7.5 `POST /memory/feedback`

### 作用

回写人工反馈和最终诊断结果。

### 请求体

```json
{
  "live_incident_id": "live_inc_202603_009",
  "accepted_case_id": "case_123",
  "accepted_pattern_id": "pattern_22",
  "accepted": true,
  "final_root_cause": "连接池参数错误",
  "effective_actions": ["回滚发布"],
  "rejected_hypotheses": ["网关故障"],
  "operator_comment": "Top1 命中，建议动作有效"
}
```

### 响应体

```json
{
  "feedback_id": "fb_001",
  "status": "accepted",
  "updated_targets": [
    "case_123",
    "pattern_22"
  ]
}
```

---

## 7.6 `GET /memory/cases/{case_id}`

### 作用

获取案例详情，供前端记忆中心使用。

### 响应体

```json
{
  "case_id": "case_123",
  "title": "订单服务发布后连接池异常",
  "service_name": "order-service",
  "severity": "P1",
  "symptoms": ["5xx 激增", "RT 上升"],
  "error_codes": ["HTTP_500", "DB_TIMEOUT"],
  "root_cause_summary": "连接池参数错误",
  "mitigation_actions": ["回滚发布"],
  "verification_actions": ["检查连接池参数"],
  "linked_patterns": ["pattern_22"],
  "graph_neighbors": [
    { "type": "RootCause", "name": "连接池参数错误" },
    { "type": "Action", "name": "回滚发布" }
  ]
}
```

---

## 8. Java 接入建议

## 8.1 Java 侧统一 Gateway

```java
public interface MemoryGateway {
    IngestResult ingest(IncidentIngestRequest request);
    MemorySearchResult search(IncidentSnapshot snapshot);
    MemoryBundle getContext(String stage, IncidentSnapshot snapshot);
    FeedbackResult feedback(MemoryFeedbackRequest request);
    CaseDetail getCase(String caseId);
}
```

## 8.2 推荐接入点

### Explore
- 先调 `/memory/context(stage=explore)`

### Plan
- 调 `/memory/context(stage=plan)`

### Execute
- 调 `/memory/context(stage=execute)`

### Elevate
- 调 `/memory/context(stage=elevate)`

### Output
- 调 `/memory/context(stage=output)`

---

## 9. MVP 迭代建议

## 9.1 第一期（3–5 天）

实现：
- `incident_raw`
- `case_card`
- `pattern_cluster`
- `feedback_record`
- `POST /ingest/incidents`
- `POST /memory/search`
- `POST /memory/context`
- `POST /memory/feedback`
- 基础 ES 检索
- 基础 GDB 点边写入

## 9.2 第二期

增强：
- `action_template`
- `diagnostic_signal_log`
- consolidation jobs
- duplicate merge
- pattern strengthening
- decay low-value links

## 9.3 第三期

增强：
- execute / elevate 视图更强
- graph context 更强
- always-on memory agent
- 规则 + feedback 联合 rerank

---

## 10. 设计取舍说明

## 10.1 为什么 Metadata DB、ES、GDB 三者都保留

因为它们解决的是不同问题：

- **Metadata DB**：业务真相、状态流转、审计、反馈
- **ES**：文本 / 向量 / 检索效率
- **GDB**：关系与上下文扩展

任何一个想“全包”，最后都容易失控。

## 10.2 为什么不让 GDB 成为主存储

GDB 适合关系，不适合承担完整文档和检索主表。

## 10.3 为什么不只用 ES

只用 ES 可以做 RAG，但很难优雅表达和维护：
- case -> pattern
- symptom -> root cause
- service -> team
- action -> root cause

这些关系还是更适合交给 GDB。

---

## 11. 最终建议

### 第一版直接拍板

- Metadata DB：一套关系库
- 向量/文本检索：继续复用现有 ES
- 图关系：阿里云 GDB
- 文件：OSS
- 服务：Python FastAPI
- 主流程：Spring AI Alibaba 不动

### 不建议第一版做的事

- 不做完整本体平台
- 不做复杂实时流处理
- 不做超大图谱前端
- 不做过度细粒度表拆分
- 不做 mem0 全量替换

### 第一版最关键的成功标准

1. 历史故障能导入并生成 `case_card`
2. 新故障能拿到可用的相似案例与模式
3. Java explore / plan / output 能明显吃到 memory 收益
4. 反馈能回写，形成闭环

