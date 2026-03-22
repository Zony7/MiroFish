# MimoRoot 基于 MiroFish 的代码改造清单

更新时间：2026-03-23  
目标：把 MiroFish 改造成阿里云故障诊断产品 `MimoRoot`  
关联文档：

- [MimoRoot 阿里云故障诊断产品方案](/Users/zonyyueli/MiroFish/docs/mimoroot-aliyun-fault-diagnosis-plan.md)
- [MimoRoot 领域模型设计](/Users/zonyyueli/MiroFish/docs/mimoroot-domain-model.md)
- [MiroFish 代码级实现原理分析](/Users/zonyyueli/MiroFish/docs/mirofish-code-level-analysis.md)

---

## 1. 目标

这份文档不是产品介绍，而是工程改造清单。  
核心问题是：

> 现有 MiroFish 哪些可以保留，哪些必须重写，按什么顺序改，第一版怎么落地。

原则：

- 先做可用的 RCA MVP
- 不保留无关的社交模拟壳
- 保留已有的图谱、报告、状态管理骨架
- 用最少改动跑出第一版价值闭环

---

## 2. 总体改造策略

建议采用“保留骨架，替换语义，逐步去 OASIS 化”的策略。

```mermaid
flowchart LR
    A["MiroFish 现有系统"] --> B["保留 Graph / Report / State 体系"]
    B --> C["替换社交域 ontology"]
    C --> D["移除 OASIS 社交仿真"]
    D --> E["新增故障诊断引擎"]
    E --> F["形成 MimoRoot MVP"]
```

具体就是：

- 保留 `project/task/report` 体系
- 保留 `graph` 构建和 `zep` 读取
- 重写 `ontology`
- 删除 `Twitter/Reddit` 语义
- 把 `simulation` 改造成 `diagnosis`

---

## 3. 模块级保留 / 重写判断

## 3.1 直接保留

这些模块可以基本保留，只做轻度改名或字段调整。

### 状态与基础设施

- [project.py](/Users/zonyyueli/MiroFish/backend/app/models/project.py)
- [task.py](/Users/zonyyueli/MiroFish/backend/app/models/task.py)
- [config.py](/Users/zonyyueli/MiroFish/backend/app/config.py)
- [llm_client.py](/Users/zonyyueli/MiroFish/backend/app/utils/llm_client.py)
- [file_parser.py](/Users/zonyyueli/MiroFish/backend/app/utils/file_parser.py)
- [text_processor.py](/Users/zonyyueli/MiroFish/backend/app/services/text_processor.py)
- [zep_paging.py](/Users/zonyyueli/MiroFish/backend/app/utils/zep_paging.py)

### 图谱相关

- [graph_builder.py](/Users/zonyyueli/MiroFish/backend/app/services/graph_builder.py)
- [zep_entity_reader.py](/Users/zonyyueli/MiroFish/backend/app/services/zep_entity_reader.py)
- [api/graph.py](/Users/zonyyueli/MiroFish/backend/app/api/graph.py)

### 报告相关

- [report_agent.py](/Users/zonyyueli/MiroFish/backend/app/services/report_agent.py)
- [api/report.py](/Users/zonyyueli/MiroFish/backend/app/api/report.py)
- [zep_tools.py](/Users/zonyyueli/MiroFish/backend/app/services/zep_tools.py)

说明：

- 报告层其实和故障诊断高度兼容
- 需要改的是 prompt 和工具语义，不是整套机制

---

## 3.2 保留结构但重写实现

这些模块有概念价值，但实现必须大改。

### `ontology_generator.py`

当前问题：

- prompt 写死社交媒体舆论模拟
- 实体强制是“能发声主体”

改造目标：

- 改成故障域 ontology 生成器
- 支持资源、服务、告警、变更、incident 等类型

建议结果：

- 文件保留
- prompt 全重写
- 后处理规则改成故障域约束

### `simulation_manager.py`

当前问题：

- 它本质上是 OASIS 仿真环境装配器

改造目标：

- 改成 `diagnosis_manager.py`
- 负责构建诊断上下文、证据子图、调用多 Agent 诊断流程

建议结果：

- 不建议在原文件上打补丁
- 复制理念，重建实现

### `simulation_runner.py`

当前问题：

- 全部围绕 OASIS 子进程和 actions.jsonl

改造目标：

- 改成 `diagnosis_runner.py`
- 负责执行多 Agent 诊断流程
- 状态输出从“轮次和动作”改为“阶段和候选根因”

建议结果：

- 重写

### `simulation_ipc.py`

当前问题：

- 仅服务于 OASIS 采访与关闭环境

改造目标：

- 如果第一版不做独立诊断子进程，可以暂时不要
- 如果后续诊断引擎独立运行，可复用“文件 IPC”思路

建议结果：

- MVP 阶段可冻结
- 第二阶段决定是否保留

### `zep_graph_memory_updater.py`

当前问题：

- 当前是把社交动作自然语言回写到图谱

改造目标：

- 改成“故障事件注入器”
- 把新出现的 alarm、metric anomaly、trace anomaly、mitigation action 注入图谱

建议结果：

- 重写语义
- 保留“批量写回 Zep”机制

---

## 3.3 直接废弃

这些模块与故障诊断目标强耦合冲突，建议直接移除出 MVP 路径。

- [oasis_profile_generator.py](/Users/zonyyueli/MiroFish/backend/app/services/oasis_profile_generator.py)
- [simulation_config_generator.py](/Users/zonyyueli/MiroFish/backend/app/services/simulation_config_generator.py)
- [run_parallel_simulation.py](/Users/zonyyueli/MiroFish/backend/scripts/run_parallel_simulation.py)
- [run_twitter_simulation.py](/Users/zonyyueli/MiroFish/backend/scripts/run_twitter_simulation.py)
- [run_reddit_simulation.py](/Users/zonyyueli/MiroFish/backend/scripts/run_reddit_simulation.py)

原因：

- 这些模块全部围绕“社交世界”构造
- 改造成本高于重写收益

---

## 4. 新模块规划

建议新增以下后端模块。

### 数据接入层

- `backend/app/services/aliyun_ingestors.py`
  - CloudMonitor / ARMS / SLS / ActionTrail 的数据接入和标准化
- `backend/app/services/topology_sync.py`
  - 同步服务依赖、资源归属、CMDB 信息

### 图谱建模层

- `backend/app/services/incident_graph_builder.py`
  - 将当前故障证据写入图谱
- `backend/app/services/evidence_extractor.py`
  - 抽取 metric/log/trace/change 证据对象

### 诊断推理层

- `backend/app/services/diagnosis_runner.py`
  - 多 Agent 诊断主流程执行器
- `backend/app/services/diagnosis_agents.py`
  - TelemetryAgent / LogAgent / TraceAgent / ChangeAgent / HistoryAgent / VerifierAgent / CommanderAgent
- `backend/app/services/root_cause_ranker.py`
  - 根因候选评分与排序
- `backend/app/services/severity_predictor.py`
  - 当前和未来严重度预测
- `backend/app/services/blast_radius_estimator.py`
  - 影响范围和扩散路径估计
- `backend/app/services/history_case_retriever.py`
  - 相似历史案例检索

### API 层

- `backend/app/api/diagnosis.py`
  - 替代原 `simulation.py` 的主要职责

---

## 5. API 改造建议

## 5.1 保留 `graph` API

保留：

- `/api/graph/ontology/generate`
- `/api/graph/build`
- 项目管理接口

调整：

- 上传材料从“舆情材料”改成“故障材料 / 历史案例 / 架构文档”

## 5.2 用 `diagnosis` API 替换 `simulation` API

建议新增：

- `POST /api/diagnosis/create`
- `POST /api/diagnosis/prepare`
- `POST /api/diagnosis/start`
- `POST /api/diagnosis/status`
- `POST /api/diagnosis/report`
- `POST /api/diagnosis/chat`

### 推荐请求流

```mermaid
flowchart LR
    A["create"] --> B["prepare"]
    B --> C["start diagnosis"]
    C --> D["status polling"]
    D --> E["generate report"]
    E --> F["chat"]
```

## 5.3 `report` API 保留

报告生成机制可以沿用，只要把 prompt 和工具语义换掉。

---

## 6. 前端改造建议

## 6.1 可以保留的前端思路

MiroFish 前端的最大价值是“五步工作流”。

建议保留，但改名：

- Step 1 图谱建模
- Step 2 故障上下文接入
- Step 3 诊断分析
- Step 4 演化预测
- Step 5 报告与交互

## 6.2 建议替换的页面内容

### 原 `Step1GraphBuild`

保留思路：

- 上传材料
- 生成 ontology
- 构建图谱

### 原 `Step2EnvSetup`

替换成：

- 当前故障上下文准备
- 拉取监控/日志/trace/变更
- 证据入图

### 原 `Step3Simulation`

替换成：

- 多 Agent 诊断执行
- 根因候选流式展示
- 影响路径视图

### 原 `Step4Report`

保留报告展示能力，替换内容语义。

### 原 `Step5Interaction`

保留交互式问答，替换成诊断追问。

---

## 7. Prompt 与 Agent 改造

## 7.1 `ontology_generator.py` prompt 重写

当前：

- 要求输出社交媒体角色和关系

改造后要求：

- 输出故障域实体类型
- 输出资源、事件、诊断关系
- 不允许输出抽象空泛概念

## 7.2 `report_agent.py` prompt 重写

当前：

- 偏“未来推演报告”

改造后：

- 偏“RCA 诊断报告”
- 强调证据、候选根因、置信度、反证、不确定性

## 7.3 Agent 角色重构

当前项目里“agent”主要是被模拟的社交角色。  
MimoRoot 里要把 agent 改成“诊断专家角色”。

建议在 `diagnosis_agents.py` 中定义：

- `TelemetryAgent`
- `LogAgent`
- `TraceAgent`
- `ChangeAgent`
- `TopologyAgent`
- `HistoryAgent`
- `HypothesisAgent`
- `VerifierAgent`
- `CommanderAgent`

---

## 8. 数据模型改造

## 8.1 `Project` 模型

可以保留 `project_id / files / ontology / graph_id` 结构。

建议新增字段：

- `scenario_type`
  - `fault_diagnosis`
- `incident_context`
  - 当前故障元信息
- `data_sources`
  - 接入了哪些阿里云源

## 8.2 新增 `Diagnosis` 模型

建议新增独立数据类，替代 `SimulationState`。

推荐字段：

- `diagnosis_id`
- `project_id`
- `graph_id`
- `incident_id`
- `status`
- `evidence_count`
- `hypothesis_count`
- `top_root_causes`
- `current_severity`
- `predicted_severity_15m`
- `predicted_severity_30m`
- `impact_summary`
- `error`

## 8.3 结果持久化

建议目录结构：

```text
uploads/diagnoses/{diagnosis_id}/
├── state.json
├── evidence.json
├── hypotheses.json
├── severity.json
├── impact_scope.json
├── diagnosis_log.jsonl
└── report_link.json
```

---

## 9. 诊断执行流改造

## 9.1 替换 `simulation` 主流程

原 MiroFish 主流程：

```text
graph -> create simulation -> prepare simulation -> start simulation -> report
```

MimoRoot 建议主流程：

```text
graph -> create diagnosis -> prepare evidence -> start diagnosis -> report
```

## 9.2 新的执行阶段

建议把 `DiagnosisRunner` 分成 6 个阶段：

1. 组装故障上下文
2. 构造 incident subgraph
3. 多 Agent 证据分析
4. 根因候选生成
5. 根因排序与验证
6. 严重度 / 影响面预测

```mermaid
flowchart TD
    A["prepare evidence"] --> B["build incident subgraph"]
    B --> C["multi-agent analysis"]
    C --> D["generate hypotheses"]
    D --> E["rank and verify"]
    E --> F["predict severity and impact"]
    F --> G["generate report"]
```

---

## 10. 报告系统改造

## 10.1 可以保留的机制

- 分章节输出
- `progress.json`
- `section_xx.md`
- `full_report.md`
- `agent_log.jsonl`

## 10.2 需要调整的结构

报告章节建议改成：

1. 事件概览
2. 当前严重度判断
3. 根因候选排序
4. 关键证据
5. 影响范围与扩散风险
6. 推荐处置动作
7. 相似历史案例
8. 不确定性说明

## 10.3 检索工具改造

现有 `zep_tools.py` 里的工具概念可保留，但语义要改：

- `quick_search`
  - 查具体实体、日志模式、告警
- `panorama_search`
  - 查 incident 全貌
- `insight_forge`
  - 生成多角度诊断问题
- `interview_agents`
  - 替换成 `ask_expert_agents`

---

## 11. 建议的开发阶段

## Phase 0：冻结社交仿真语义

目标：

- 不再新增任何社交模拟功能
- 先把 MiroFish 的当前结构稳定住

动作：

- 新增 `docs/`
- 冻结 `scripts/run_*simulation.py` 的改动范围

## Phase 1：MVP 图谱诊断版

目标：

- 有输入
- 有图谱
- 有诊断
- 有报告

动作：

- 重写 `ontology_generator.py`
- 新增 `diagnosis.py`
- 新增 `diagnosis_runner.py`
- 新增 `root_cause_ranker.py`
- 报告 prompt 改成 RCA 语义

验收标准：

- 能接入一份历史故障材料
- 能生成 incident 图谱
- 能输出 Top-K 根因候选报告

## Phase 2：多源数据接入版

目标：

- 直接接阿里云数据

动作：

- 新增 `aliyun_ingestors.py`
- 新增 `topology_sync.py`
- 新增 `evidence_extractor.py`

验收标准：

- 能吃 CloudMonitor / ARMS / SLS 最小集成数据

## Phase 3：演化预测版

目标：

- 能预测影响面与严重度

动作：

- 新增 `severity_predictor.py`
- 新增 `blast_radius_estimator.py`
- 新增历史案例召回

验收标准：

- 能输出未来 15/30 分钟等级预测
- 能输出影响范围路径

---

## 12. 代码文件迁移建议

## 12.1 建议新增命名映射

- `simulation.py` -> `diagnosis.py`
- `SimulationManager` -> `DiagnosisManager`
- `SimulationRunner` -> `DiagnosisRunner`
- `simulation_id` -> `diagnosis_id`
- `simulation_requirement` -> `diagnosis_goal` 或 `incident_goal`

## 12.2 命名替换原则

不要在代码里继续保留大量 `simulation_*` 语义，否则团队认知会混乱。

建议：

- 新逻辑全部用 `diagnosis_*`
- 老文件逐步废弃，不做半旧半新混杂

---

## 13. 风险点

## 13.1 最大风险：旧语义污染新系统

如果硬在 `simulation` 语义上改，最后会变成：

- 名字叫 simulation
- 实际做 diagnosis

这会让后续维护非常痛苦。

建议：

- 新增 diagnosis 主线
- 老 simulation 主线逐步下线

## 13.2 第二风险：过早追求“多 Agent 很炫”

MVP 必须先验证：

- 图谱是否有用
- 证据是否够全
- 根因排序是否靠谱

多 Agent 只是实现方式，不是产品价值本身。

## 13.3 第三风险：把报告写得很漂亮但诊断不准

优先级必须是：

1. 证据质量
2. 排序质量
3. 报告表达

---

## 14. 最小可执行改造清单

如果只做 2-3 周 MVP，我建议只做下面这些：

- 重写 `ontology_generator.py`
- 新增 `diagnosis.py`
- 新增 `diagnosis_runner.py`
- 新增 `root_cause_ranker.py`
- 调整 `report_agent.py` 为 RCA 语义
- 前端把 Step 2/3/4 改成 diagnosis 流程

先不要做：

- 实时流式接入
- 自动处置
- 自由故障仿真
- 多进程分布式 Agent

---

## 15. 第一批建议创建的文件

建议直接新建这些文件作为第一批工程起点：

- `backend/app/api/diagnosis.py`
- `backend/app/models/diagnosis.py`
- `backend/app/services/diagnosis_runner.py`
- `backend/app/services/diagnosis_agents.py`
- `backend/app/services/root_cause_ranker.py`
- `backend/app/services/incident_graph_builder.py`
- `backend/app/services/evidence_extractor.py`
- `backend/app/services/aliyun_ingestors.py`

同时修改：

- `backend/app/__init__.py`
- `backend/app/api/__init__.py`
- `backend/app/services/ontology_generator.py`
- `backend/app/services/report_agent.py`

---

## 16. 最终建议

最合理的工程路线不是“把 MiroFish 改一改继续叫 simulation”，而是：

> **用 MiroFish 的图谱与报告框架，另起一条 `diagnosis` 主线，逐步长成 MimoRoot。**

一句话执行建议：

- **Graph / Report 保留**
- **Simulation 语义下线**
- **Diagnosis 主线新建**

这样改造成本最低，长期维护也最清晰。

