# MiroFish 代码级实现原理分析

更新时间：2026-03-22  
分析范围：基于本地源码静态阅读  
仓库路径：`/Users/zonyyueli/MiroFish`

---

## 1. 这份文档关注什么

上一份报告偏“项目定位和产品价值”。  
这份文档只回答一个问题：

> **MiroFish 这个项目在代码层面到底是怎么工作的？**

重点不是宣传语，而是：

- 服务如何启动
- API 如何分层
- 项目状态如何保存
- 图谱如何构建
- Agent 如何生成
- 模拟如何启动和监控
- 报告如何分章节生成
- 整个系统的真实控制流是什么

---

## 2. 先说结论：它本质上是一个编排系统

从代码结构看，MiroFish 不是“某个单一核心算法实现”，而是一个 **AI 编排层**。

它把以下组件串了起来：

- Flask：提供 API 和工作流入口
- OpenAI 兼容 LLM：用于生成 ontology、人设、配置、报告
- Zep Cloud：用于图谱、记忆、检索
- OASIS / CAMEL：用于社交平台多智能体仿真
- 本地文件系统：用于保存项目、模拟状态、报告、日志、IPC 命令

也就是说，它的“核心”不是某个模型，而是：

```mermaid
flowchart LR
    A["用户输入"] --> B["Flask API"]
    B --> C["项目状态与文件存储"]
    B --> D["LLM 编排"]
    B --> E["Zep 图谱/检索"]
    B --> F["OASIS 仿真引擎"]
    D --> G["生成结构化结果"]
    E --> G
    F --> G
    G --> H["前端工作流与报告输出"]
```

---

## 3. 目录结构和职责划分

项目目录可以概括成三层：

```text
MiroFish/
├── backend/                # Flask 后端，核心编排逻辑
│   ├── app/
│   │   ├── api/            # graph / simulation / report 路由
│   │   ├── models/         # Project / Task 状态模型
│   │   ├── services/       # 真正的业务逻辑
│   │   └── utils/          # 文件解析、日志、LLM 封装、Zep 分页
│   ├── scripts/            # OASIS 仿真启动脚本
│   └── run.py              # Flask 入口
├── frontend/               # Vue 前端工作台
└── docs/                   # 分析文档
```

### 3.1 后端目录最重要

后端真正决定了系统能力。  
其中最核心的是：

- `app/api/graph.py`
- `app/api/simulation.py`
- `app/api/report.py`
- `app/services/ontology_generator.py`
- `app/services/graph_builder.py`
- `app/services/simulation_manager.py`
- `app/services/simulation_runner.py`
- `app/services/report_agent.py`

可以把后端理解成三个阶段控制器：

```mermaid
flowchart LR
    G["/api/graph"] --> S["/api/simulation"] --> R["/api/report"]
```

---

## 4. 服务启动流程

后端入口非常直接。

### 4.1 `backend/run.py`

职责：

- 做 Windows UTF-8 兼容处理
- 校验环境变量
- 创建 Flask app
- 启动服务

实现要点：

- 启动前调用 `Config.validate()`，强依赖：
  - `LLM_API_KEY`
  - `ZEP_API_KEY`
- 默认端口 `5001`
- 通过 `create_app()` 进入 Flask 工厂模式

### 4.2 `backend/app/__init__.py`

职责：

- 初始化 Flask
- 配置 JSON 输出编码
- 初始化日志
- 启用 CORS
- 注册蓝图
- 注册仿真进程清理器

它做的事情不复杂，但很关键：

```mermaid
sequenceDiagram
    participant Main as run.py
    participant App as create_app()
    participant Runner as SimulationRunner
    participant API as graph/simulation/report

    Main->>App: create_app()
    App->>Runner: register_cleanup()
    App->>API: register_blueprint()
    App-->>Main: Flask app
    Main->>Main: app.run()
```

这里体现出一个重要事实：

**MiroFish 的仿真子进程不是独立服务，而是由 Flask 后端直接托管和清理。**

---

## 5. 配置系统

### 5.1 `backend/app/config.py`

配置源来自根目录 `.env`。

核心配置包括：

- `LLM_API_KEY`
- `LLM_BASE_URL`
- `LLM_MODEL_NAME`
- `ZEP_API_KEY`
- `OASIS_DEFAULT_MAX_ROUNDS`
- 上传目录、文件格式、报告参数等

这一层说明：

- LLM 不是写死 OpenAI，而是任何 OpenAI SDK 兼容服务都行
- Zep 是强依赖
- OASIS 的轮数和报告参数都有默认值

从工程角度看，MiroFish 是一个 **外部能力胶水层**。

---

## 6. 系统的三个主 API 域

后端 API 被拆成三个蓝图：

- `graph_bp`
- `simulation_bp`
- `report_bp`

对应代码在 `backend/app/api/__init__.py`。

### 6.1 `graph` 域

负责：

- 项目创建
- 文件上传
- 文本提取
- ontology 生成
- 图谱构建

### 6.2 `simulation` 域

负责：

- 读取图谱实体
- 创建 simulation
- 准备 simulation
- 启动/停止 simulation
- 采访模拟中的 agent

### 6.3 `report` 域

负责：

- 异步启动报告生成
- 查询报告生成状态
- 获取报告内容
- 获取报告日志和分章节内容

整体控制流是：

```mermaid
flowchart LR
    A["graph API"] --> B["simulation API"] --> C["report API"]
```

---

## 7. 持久化模型：Project 和 Task

这里是整个项目很重要、但容易被忽略的一层。

MiroFish 没有引入数据库作为主状态存储。  
它大量使用 **文件系统 + JSON 文件** 来保存运行状态。

### 7.1 `ProjectManager`

文件：`backend/app/models/project.py`

职责：

- 创建项目目录
- 保存项目元信息
- 保存上传文件
- 保存提取后的文本
- 列出/删除项目

项目目录结构大致是：

```text
uploads/projects/{project_id}/
├── project.json
├── extracted_text.txt
└── files/
    ├── xxxxxxxx.pdf
    ├── xxxxxxxx.txt
    └── ...
```

这说明前端不是每一步都把大对象传来传去，而是：

- 第一步上传后
- 后续流程都只通过 `project_id` 拉上下文

这是个对 demo/原型很实用的设计。

### 7.2 `TaskManager`

文件：`backend/app/models/task.py`

职责：

- 跟踪长任务状态
- 保存进度百分比
- 保存消息、错误和结果

注意这里不是落盘，而是：

- 使用单例
- 把任务存在进程内内存里

这意味着：

- 短期运行很方便
- 服务重启后任务状态会丢

所以它更像“轻量任务状态机”，不是生产级调度系统。

---

## 8. 图谱阶段的代码实现原理

图谱阶段分两步：

1. 生成 ontology
2. 使用 ontology + 文本构建 Zep graph

---

## 9. Ontology 生成器：先定义世界规则

文件：`backend/app/services/ontology_generator.py`

这是图谱阶段的第一核心组件。

### 9.1 它的本质

它不是从文本里直接抽实体，而是先让 LLM 设计 schema。

这一步的产出是：

- `entity_types`
- `edge_types`
- `analysis_summary`

### 9.2 实现特点

#### 特点 1：提示词非常强约束

系统提示词里写了非常多硬规则：

- 必须是社交媒体舆论模拟
- 必须正好 10 个实体类型
- 后两个必须是 `Person` 和 `Organization`
- 实体不能是抽象概念
- 属性名不能用保留字

这说明 ontology 生成并不是完全自由的，而是为了后续 Zep 和 OASIS 适配服务。

#### 特点 2：输入文本会被截断

`MAX_TEXT_LENGTH_FOR_LLM = 50000`

这意味着：

- 原始文本再长，ontology 生成只看前 5 万字符
- 这是为了控制 prompt 长度和成本

#### 特点 3：生成后还要做后处理

`_validate_and_process()` 会：

- 确保字段存在
- 限制实体和关系数量
- 自动补兜底类型
- 控制 description 长度

所以它不是“完全信任模型”，而是：

**LLM 生成 + 程序修正**

### 9.3 为什么这一步重要

后续所有逻辑都依赖这份 ontology：

- 图谱节点类型
- 可筛选实体类型
- OASIS profile 生成上下文
- 报告时的结构化检索

所以可以把它看成：

> “世界建模 DSL 的自动生成器”

---

## 10. GraphBuilder：把文本转成 Zep 图谱

文件：`backend/app/services/graph_builder.py`

这是图谱阶段第二核心组件。

### 10.1 关键职责

- 创建 graph
- 把 ontology 动态注册到 Zep
- 文本切块
- 批量送入 Zep
- 等待 Zep 处理完成
- 获取图谱信息

### 10.2 控制流程

```mermaid
flowchart TD
    A["build_graph_async()"] --> B["创建 Task"]
    B --> C["后台线程 _build_graph_worker()"]
    C --> D["create_graph()"]
    D --> E["set_ontology()"]
    E --> F["split_text()"]
    F --> G["add_text_batches()"]
    G --> H["_wait_for_episodes()"]
    H --> I["_get_graph_info()"]
    I --> J["Task complete"]
```

### 10.3 最有技术含量的一段：动态创建 ontology 类型

在 `set_ontology()` 里，它不是把 JSON 原样丢给 Zep，而是：

- 根据 ontology JSON
- 动态创建 `EntityModel` 子类
- 动态创建 `EdgeModel` 子类
- 再调用 `client.graph.set_ontology()`

这一点很关键。

原因是 Zep SDK 的 ontology 接口不是简单的 JSON schema，而是需要 Pydantic 风格类型。

也就是说，这里做了一层：

```text
LLM 输出 JSON ontology
        ↓
Python 动态生成类型类
        ↓
Zep SDK ontology 注册
```

这是 MiroFish 和 Zep 之间真正的适配层。

### 10.4 文本送入方式

文本先被 `TextProcessor.split_text()` 切成 chunk，再包成 `EpisodeData(data=chunk, type="text")` 分批送入 Zep。

这说明：

- MiroFish 不自己抽实体
- 它把抽取工作交给 Zep 的 graph ingestion

### 10.5 图谱阶段的真实技术判断

这里的“智力”主要不在 MiroFish 自己，而在：

- ontology prompt
- Zep 的 graph extraction

MiroFish 的原创价值在于：

- 做好了中间层适配
- 包装成异步任务
- 给前端持续反馈进度

---

## 11. Zep 分页和实体读取：把静态图谱变成可用上下文

相关文件：

- `backend/app/utils/zep_paging.py`
- `backend/app/services/zep_entity_reader.py`

### 11.1 `zep_paging.py`

作用很纯粹：

- 自动处理 Zep 的 cursor 分页
- 支持单页重试
- 对调用方屏蔽分页细节

这类工具文件虽然不起眼，但很关键，因为它决定：

- 图谱读取是否稳定
- 大图谱是否能完整取回

### 11.2 `ZepEntityReader`

作用是把“图谱里的节点集合”变成“可参与模拟的实体集合”。

核心逻辑：

- 拉取所有节点和边
- 过滤掉只有默认标签 `Entity/Node` 的节点
- 只保留带自定义标签的节点
- 可选地补充相关边和关联节点

这实际上定义了：

> 什么样的图谱节点才算“模拟角色候选人”

它不是从 ontology 定义表里再生成实体，而是从 **Zep 抽取结果** 中二次筛选。

这一步把“图谱世界”收缩成“可扮演世界”。

---

## 12. SimulationManager：把图谱转换成仿真输入

文件：`backend/app/services/simulation_manager.py`

这是整个系统里最核心的 orchestrator 之一。

### 12.1 它管理什么

- simulation 元数据
- 仿真目录
- 实体读取
- Agent profile 生成
- simulation config 生成
- 文件保存

### 12.2 simulation 目录结构

根据代码逻辑，一个 simulation 会在 `uploads/simulations/{simulation_id}` 下保存一整套数据。

大致包含：

```text
uploads/simulations/{simulation_id}/
├── state.json
├── simulation_config.json
├── reddit_profiles.json
├── twitter_profiles.csv
├── run_state.json
├── simulation.log
├── twitter/
│   └── actions.jsonl
├── reddit/
│   └── actions.jsonl
├── ipc_commands/
└── ipc_responses/
```

这说明 simulation 不是抽象对象，而是一个 **文件夹级运行单元**。

### 12.3 `create_simulation()`

这里只创建状态，不启动任何重任务。

它会：

- 分配 `simulation_id`
- 保存基础状态到 `state.json`

### 12.4 `prepare_simulation()`

这是真正复杂的部分。

流程是：

```mermaid
flowchart TD
    A["load state"] --> B["ZepEntityReader 过滤实体"]
    B --> C["OasisProfileGenerator 生成人设"]
    C --> D["SimulationConfigGenerator 生成参数"]
    D --> E["保存 profile 和 config 文件"]
    E --> F["state.status = READY"]
```

这一层非常关键，因为它把：

- 图谱实体
- 人设
- 时间配置
- 事件配置
- 平台参数

全部变成 OASIS 脚本能直接消费的文件。

所以 `SimulationManager` 的本质是：

> “仿真环境装配器”

---

## 13. OasisProfileGenerator：把实体节点人格化

文件：`backend/app/services/oasis_profile_generator.py`

### 13.1 输入

- `EntityNode`
  - name
  - labels
  - summary
  - attributes
  - related edges/nodes

### 13.2 输出

- `OasisAgentProfile`
  - user_id
  - username
  - bio
  - persona
  - age / gender / mbti / country / profession
  - 平台相关统计值

### 13.3 它为什么不是简单映射

因为它中间会做两件事：

- 根据实体类型判断是个人还是组织
- 使用 Zep 再做一次检索补充上下文

所以生成 profile 时不是只看一个节点，而是看“节点在图中的位置和语义背景”。

这是个非常典型的设计：

```text
Graph node
  → semantic enrichment
  → persona generation
  → OASIS profile
```

### 13.4 工程上的意义

这一步完成了从“知识图谱实体”到“行为主体”的转换。  
没有这一步，图谱和仿真是两套断开的系统。

---

## 14. SimulationConfigGenerator：自动生成仿真世界参数

文件：`backend/app/services/simulation_config_generator.py`

这是另一个容易被低估的组件。

### 14.1 它在解决什么问题

如果没有它，用户必须手动配置：

- 模拟时长
- 每轮多久
- 哪些角色更活跃
- 谁对谁更敏感
- 初始事件是什么
- 高峰时段是什么

这个成本非常高。

### 14.2 它的做法

采用 **分步生成策略**：

1. 时间配置
2. 事件配置
3. 分批生成 agent 配置
4. 平台配置

这样做的目的很明确：

- 降低单次 prompt 长度
- 避免大模型一次输出超长 JSON
- 能做细粒度进度回调

### 14.3 输出模型

核心输出对象是 `SimulationParameters`，里面包括：

- `time_config`
- `agent_configs`
- `event_config`
- `twitter_config`
- `reddit_config`

它本质上是：

> “从图谱世界推导仿真控制参数”

### 14.4 隐含的设计立场

代码里内置了中国作息时间的默认节律配置。  
这不是小细节，而是说明：

- 仿真并不是完全抽象
- 它默认假设一个中文互联网行为模型

---

## 15. SimulationRunner：真正把 OASIS 跑起来

文件：`backend/app/services/simulation_runner.py`

如果说 `SimulationManager` 是装配器，  
那 `SimulationRunner` 就是发车器和监控器。

### 15.1 关键职责

- 启动仿真脚本子进程
- 把状态写入 `run_state.json`
- 监控 actions 日志
- 统计轮次和动作数
- 可选地把行为回写图谱
- 停止和清理进程

### 15.2 启动方式

它不是在进程内直接 import OASIS 然后执行，而是：

- 通过 `subprocess.Popen`
- 启动 `backend/scripts/run_parallel_simulation.py`
- 工作目录设为 simulation 目录

这种设计很实用，因为它把仿真和 Web 进程隔离开了。

### 15.3 为什么用子进程而不是线程

因为仿真环境：

- 运行时间长
- 输出日志多
- 有自己的依赖和状态
- 可能崩溃

放到独立进程后，Web 服务更稳定，也便于 kill 和清理。

### 15.4 运行状态如何维护

`SimulationRunState` 保存：

- 当前轮次
- 总轮次
- 各平台运行状态
- 动作数量
- 最近动作
- 进程 PID

同时写到 `run_state.json`，方便 API 查询。

### 15.5 日志驱动监控

仿真过程中，它不是直接拿 OASIS 内存对象做监控，而是读：

- `twitter/actions.jsonl`
- `reddit/actions.jsonl`

这是一种典型的 **日志驱动状态同步** 设计：

```mermaid
flowchart LR
    A["OASIS 子进程"] --> B["actions.jsonl"]
    B --> C["SimulationRunner 监控线程"]
    C --> D["run_state.json"]
    D --> E["前端轮询状态"]
```

优点：

- 和子进程天然解耦
- 崩溃后还能通过日志恢复部分状态

缺点：

- 有轮询延迟
- 逻辑不如直接事件流优雅

---

## 16. OASIS 脚本层：真正的仿真执行体

核心文件：

- `backend/scripts/run_parallel_simulation.py`
- `backend/scripts/run_twitter_simulation.py`
- `backend/scripts/run_reddit_simulation.py`

### 16.1 为什么脚本层独立

这些脚本：

- 直接和 OASIS / CAMEL 打交道
- 负责日志写入
- 负责 IPC 命令处理
- 负责环境生命周期

也就是说，Flask 不直接操作 OASIS 环境对象，  
而是通过脚本进程间接控制。

### 16.2 `run_parallel_simulation.py`

这是双平台脚本，最关键。

它负责：

- 初始化环境变量
- 初始化日志
- 加载配置
- 同时启动 Twitter 和 Reddit 风格环境
- 生成动作日志
- 在模拟结束后保活环境等待采访命令

这一点很重要：

**模拟结束后它不一定立刻退出。**

因为 ReportAgent 和交互接口还可能要去采访 agent。

这说明它不只是“跑一遍模拟”，而是在管理一个短生命周期的数字世界实例。

---

## 17. IPC 机制：后端如何采访仿真中的 Agent

文件：`backend/app/services/simulation_ipc.py`

这是一个非常典型但也很实用的设计。

### 17.1 做法

它没有用 socket、消息队列或者 gRPC。  
而是用文件系统做 IPC：

- Flask 写命令到 `ipc_commands/`
- 仿真脚本轮询命令目录
- 执行后把结果写到 `ipc_responses/`
- Flask 轮询响应目录拿结果

```mermaid
sequenceDiagram
    participant API as Flask API
    participant CMD as ipc_commands
    participant SIM as Simulation Script
    participant RES as ipc_responses

    API->>CMD: 写入命令 JSON
    SIM->>CMD: 轮询发现命令
    SIM->>SIM: 执行采访/关闭操作
    SIM->>RES: 写入响应 JSON
    API->>RES: 轮询读取结果
```

### 17.2 为什么这样做

优点：

- 简单
- 调试友好
- 不需要单独部署 IPC 服务

缺点：

- 性能一般
- 延迟较高
- 并发控制粗糙

这再次说明项目的工程定位：

**优先可用和可演示，而不是极致架构优雅。**

---

## 18. 图谱记忆回写：仿真世界会反过来更新知识图谱

文件：`backend/app/services/zep_graph_memory_updater.py`

这是项目里非常值得注意的一层。

### 18.1 作用

它把仿真中的 Agent 行为，转成自然语言 episode，再发回 Zep。

例如：

- 发帖
- 点赞
- 转发
- 引用
- 关注
- 评论

都会被描述成自然语言句子。

### 18.2 这样做的意义

Zep 图谱一开始只有“原始材料记忆”。  
回写之后，图谱会增加“仿真演化记忆”。

于是报告 Agent 检索时看到的就不是静态世界，而是演化过的世界。

### 18.3 它的设计风格

不是直接构造结构化边，而是：

- 行为 -> 自然语言描述
- 自然语言 -> Zep 再抽实体/关系

这种做法灵活，但也意味着图谱质量依赖 Zep 的抽取效果。

---

## 19. ReportAgent：整个系统里最“Agentic”的部分

文件：`backend/app/services/report_agent.py`

这是项目里体量最大、工程设计也最完整的文件之一。

### 19.1 它管理的不只是报告文本

它定义了：

- `ReportStatus`
- `ReportSection`
- `ReportOutline`
- `Report`
- `ReportLogger`
- `ReportConsoleLogger`
- `ReportManager`
- `ReportAgent`

这意味着“报告”在 MiroFish 里是一个完整子系统，不只是一个函数。

---

## 20. ReportManager：报告文件系统就是一个小型状态机

`ReportManager` 把报告保存在一个文件夹里。

目录结构：

```text
uploads/reports/{report_id}/
├── meta.json
├── outline.json
├── progress.json
├── section_01.md
├── section_02.md
├── ...
├── full_report.md
├── agent_log.jsonl
└── console_log.txt
```

这套结构非常适合：

- 前端轮询进度
- 增量展示章节
- 回放 agent 行为
- 调试报告质量

### 20.1 为什么这样设计很聪明

因为报告生成是长任务，如果只在最后一次性返回：

- 用户等待时间长
- 中间出错不透明
- 无法实时展示

而现在它可以：

- 先写 `outline.json`
- 再逐章写 `section_xx.md`
- 同步更新 `progress.json`
- 最后组装 `full_report.md`

这使前端可以实现“边生成边看”。

---

## 21. ReportAgent 的真正执行流程

### 21.1 第一步：规划大纲

`plan_outline()`

它会先通过 `zep_tools.get_simulation_context()` 拿上下文，再让 LLM 输出：

- 报告标题
- 摘要
- 章节列表

如果失败，会 fallback 到默认 3 章结构。

### 21.2 第二步：逐章节生成

核心函数是 `_generate_section_react()`。

它是整个系统最典型的 agent loop。

控制逻辑：

```mermaid
flowchart TD
    A["给定章节和上下文"] --> B["LLM 思考"]
    B --> C{"是否调用工具?"}
    C -- Yes --> D["执行工具"]
    D --> E["把 Observation 回填给 LLM"]
    E --> B
    C -- No, 但未完成 --> B
    C -- Final Answer --> F["生成章节"]
```

### 21.3 工具集

它定义了四个核心工具：

- `insight_forge`
- `panorama_search`
- `quick_search`
- `interview_agents`

这说明它不是让模型“凭空写报告”，而是要求模型先检索，再写。

### 21.4 约束机制

代码里有一堆 guardrail：

- 每章节最大工具调用次数
- 最少工具调用次数
- 解析 `<tool_call>` 块
- 防止同时输出工具调用和 final answer
- 处理裸 JSON 工具调用
- 达到上限后强制收尾

这些逻辑说明开发者已经遇到过大量 agent 输出不稳定问题，并做了经验化修补。

换句话说：

**`report_agent.py` 很大一部分代码不是业务逻辑，而是在和 LLM 的不稳定输出作斗争。**

---

## 22. `zep_tools.py`：报告 Agent 的检索武器库

这个服务封装了多个面向报告写作的检索能力。

核心思想不是“查一条结果”，而是给写作阶段提供不同粒度的上下文：

- `QuickSearch`：适合点查
- `PanoramaSearch`：适合看事件全貌和历史演化
- `InsightForge`：适合深度分析和多角度拆解

这层设计非常重要，因为它把“图谱检索”从底层 API 提升成了“写作工具”。

---

## 23. 前端如何消费后端

前端不是本文重点，但有一个实现层事实很重要：

前端整体是围绕后端状态机设计的。

它的 5 步流程对应的就是后端主链路：

```mermaid
flowchart LR
    A["Step 1 Graph Build"] --> B["Step 2 Env Setup"]
    B --> C["Step 3 Simulation"]
    C --> D["Step 4 Report"]
    D --> E["Step 5 Interaction"]
```

这说明整个系统的真实“产品骨架”不在前端，而在后端 API 顺序关系。

---

## 24. 一条完整请求从进来到输出的代码级路径

这里给一个最完整的例子。

### 输入：用户上传文件并希望做一次预测推演

### 代码级路径

```mermaid
sequenceDiagram
    participant FE as Frontend
    participant Graph as /api/graph
    participant Sim as /api/simulation
    participant Rep as /api/report
    participant LLM as LLM
    participant Zep as Zep
    participant OASIS as OASIS Script

    FE->>Graph: 上传文件 + simulation_requirement
    Graph->>LLM: 生成 ontology
    Graph->>Zep: 创建 graph + set ontology + add text
    Graph-->>FE: 返回 project_id / graph_id

    FE->>Sim: create simulation
    FE->>Sim: prepare simulation
    Sim->>Zep: 读取并过滤实体
    Sim->>LLM: 生成人设与仿真配置
    Sim-->>FE: simulation ready

    FE->>Sim: start simulation
    Sim->>OASIS: 启动子进程
    OASIS-->>Sim: actions.jsonl
    Sim-->>FE: run_state

    FE->>Rep: generate report
    Rep->>Zep: 检索上下文
    Rep->>LLM: 规划大纲
    Rep->>Zep: 分章节检索
    Rep->>OASIS: 采访 agent
    Rep->>LLM: 分章节写作
    Rep-->>FE: progress + report files
```

---

## 25. 代码层面的优点

### 25.1 编排层非常完整

它不是“能跑某一部分”，而是从输入到输出形成闭环。

### 25.2 文件系统状态设计很实用

项目、simulation、report 都有自己的目录结构，调试和恢复都很方便。

### 25.3 Agent/report 过程可观测性不错

`progress.json`、`agent_log.jsonl`、`console_log.txt` 这类设计，对于长任务非常有价值。

### 25.4 和外部系统的适配层写得比较清楚

- Zep 的分页封装
- ontology 动态类型转换
- OASIS 子进程包装
- 文件型 IPC

这些都不是花哨代码，但都是系统真正能跑起来的关键。

---

## 26. 代码层面的局限

### 26.1 强依赖外部服务

没有：

- LLM API
- Zep API
- OASIS 依赖

系统基本跑不起来。

### 26.2 状态管理是“原型级”

- `TaskManager` 在内存
- `ProjectManager` 和 `ReportManager` 用文件
- 部分状态可恢复，部分不可恢复

这对 demo 没问题，但对大规模多租户服务不够。

### 26.3 域模型带有很强的舆情场景偏置

不是通用 agent framework，而是“社交媒体世界”专用拼装框架。

### 26.4 Agent 可靠性靠大量 guardrail 修补

`report_agent.py` 里有很多“补丁式约束”，反映出 LLM agent loop 的稳定性问题仍然存在。

---

## 27. 最终判断：代码的真正价值在哪里

如果只看 README，会以为它的核心是“超级预测模型”。  
如果看代码，会发现它的真正价值是：

### 第一层价值：编排

把多个复杂子系统接起来，而且顺序正确、状态可追踪。

### 第二层价值：适配

把：

- ontology JSON
- Zep graph
- graph entity
- OASIS profile
- simulation logs
- report sections

这些原本不同形态的数据结构接通了。

### 第三层价值：产品化

它不是一堆研究脚本，而是一个能让用户连续操作的工作流系统。

所以，如果用一句最准确的话来总结代码实现原理：

> **MiroFish 是一个以 Flask 为控制面、以文件系统为状态面、以 Zep 为记忆面、以 OASIS 为行为面、以 LLM 为生成面的多智能体仿真编排系统。**

---

## 28. 关键源码索引

启动与配置：

- `/Users/zonyyueli/MiroFish/backend/run.py`
- `/Users/zonyyueli/MiroFish/backend/app/__init__.py`
- `/Users/zonyyueli/MiroFish/backend/app/config.py`

API：

- `/Users/zonyyueli/MiroFish/backend/app/api/__init__.py`
- `/Users/zonyyueli/MiroFish/backend/app/api/graph.py`
- `/Users/zonyyueli/MiroFish/backend/app/api/simulation.py`
- `/Users/zonyyueli/MiroFish/backend/app/api/report.py`

状态模型：

- `/Users/zonyyueli/MiroFish/backend/app/models/project.py`
- `/Users/zonyyueli/MiroFish/backend/app/models/task.py`

图谱阶段：

- `/Users/zonyyueli/MiroFish/backend/app/services/ontology_generator.py`
- `/Users/zonyyueli/MiroFish/backend/app/services/graph_builder.py`
- `/Users/zonyyueli/MiroFish/backend/app/services/zep_entity_reader.py`
- `/Users/zonyyueli/MiroFish/backend/app/utils/zep_paging.py`

模拟阶段：

- `/Users/zonyyueli/MiroFish/backend/app/services/simulation_manager.py`
- `/Users/zonyyueli/MiroFish/backend/app/services/oasis_profile_generator.py`
- `/Users/zonyyueli/MiroFish/backend/app/services/simulation_config_generator.py`
- `/Users/zonyyueli/MiroFish/backend/app/services/simulation_runner.py`
- `/Users/zonyyueli/MiroFish/backend/app/services/simulation_ipc.py`
- `/Users/zonyyueli/MiroFish/backend/app/services/zep_graph_memory_updater.py`
- `/Users/zonyyueli/MiroFish/backend/scripts/run_parallel_simulation.py`

报告阶段：

- `/Users/zonyyueli/MiroFish/backend/app/services/report_agent.py`
- `/Users/zonyyueli/MiroFish/backend/app/services/zep_tools.py`

前端流程：

- `/Users/zonyyueli/MiroFish/frontend/src/router/index.js`
- `/Users/zonyyueli/MiroFish/frontend/src/views/MainView.vue`
- `/Users/zonyyueli/MiroFish/frontend/src/components/Step1GraphBuild.vue`
- `/Users/zonyyueli/MiroFish/frontend/src/components/Step2EnvSetup.vue`
- `/Users/zonyyueli/MiroFish/frontend/src/components/Step3Simulation.vue`
- `/Users/zonyyueli/MiroFish/frontend/src/components/Step4Report.vue`
- `/Users/zonyyueli/MiroFish/frontend/src/components/Step5Interaction.vue`

