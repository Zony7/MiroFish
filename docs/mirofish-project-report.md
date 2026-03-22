# 🐟 MiroFish 项目深度拆解与系统图解

> [!NOTE]
> **更新时间**：2026-03-22  
> **研究方式**：基于仓库 README 与本地源码静态分析  
> **仓库地址**：[666ghj/MiroFish](https://github.com/666ghj/MiroFish?tab=readme-ov-file)

---

## 🎯 1. 核心定位：一句话认清 MiroFish

> [!IMPORTANT]  
> **MiroFish 并不是一个“通用预测万物”的底层算法模型，而是一个高度集成化的「面向社交舆情的多智能体沙盘推演工作台」。**

它将复杂的技术栈整合为一条流畅的“产品级”流水线：

```mermaid
mindmap
  root((MiroFish<br/>核心能力闭环))
    (上传材料)
      自动理解提取
      定义角色类型
    (构建社会记忆)
      分块入库
      图谱知识构建
    (生成灵魂角色)
      抽取可扮演实体
      赋予立体人设
    (双平台沙盘演化)
      Twitter 广场模拟
      Reddit 社区互动
    (自动研判研报)
      结果反写记忆
      多工具协作撰写
```

---

## 🧭 2. 产品全视角：它是怎么运转的？

MiroFish 最大的亮点在于它提供了一个极其完整的五步工作流，我们从“用户体验视角”来看看它的运行旅程：

```mermaid
journey
    title MiroFish 核心演化旅程
    section 第一阶段：世界观初始化
      上传背景材料: 5: 用户
      提取本体与关系: 4: 系统
    section 第二阶段：记忆图谱构建
      构建底层关系网: 4: ZepGraph
      生成可扮演角色: 5: 系统
    section 第三阶段：社会环境配置
      设定运行参数与作息: 3: 系统
      分配阵营与立场: 4: OASIS
    section 第四阶段：平行宇宙干涉
      Twitter 意见广场: 5: Agent
      Reddit 话题社区: 5: Agent
      动作反写补充图谱: 4: 系统
    section 第五阶段：上帝视角验收
      多工具协同写报告: 5: 报告Agent
      沙盘角色对话追问: 4: 用户
```

---

## ⚖️ 3. 能力边界：什么能做，什么不能做？

许多人会被 README 中的“预测万物”吸引，但从源码设计来看，其实它的应用场景是有**明确边界**的：

| 🟢 极度适合：社交环境推演 | 🔴 并不适用：严谨科学预测 |
| :--- | :--- |
| **校园危机公关推演**（预测各方阵营反应） | **高精度数值预测**（如金融大盘、天气） |
| **政策发布时的舆论推演**（测试传播节点） | **强实时控制系统**（如工业、自动驾驶） |
| **粉圈文化或社群冲突模拟**（测试传播对流） | **非社交互动型推演**（如纯物理计算） |
| **历史/小说角色的人际推演**（如红楼模拟） | **严格可审计的金融量化模型** |

> [!WARNING]
> 其核心强项是：**模拟“人与群、圈子与圈子”产生的链式传播与对冲效应**，而不是给出统计学意义上的严格概率值或绝对数值。

---

## 🏗️ 4. 系统技术架构解析

MiroFish 不造核心基础轮子（不自研大模型或图数据库），而是做了一个**出色的架构集成者**。

```mermaid
flowchart TB
    classDef frontend fill:#3b82f6,stroke:#1d4ed8,color:#fff,stroke-width:2px,rx:10px,ry:10px;
    classDef backend fill:#10b981,stroke:#047857,color:#fff,stroke-width:2px,rx:10px,ry:10px;
    classDef external fill:#f59e0b,stroke:#b45309,color:#fff,stroke-width:2px,rx:10px,ry:10px;
    classDef db fill:#8b5cf6,stroke:#6d28d9,color:#fff,stroke-width:2px,rx:10px,ry:10px;

    subgraph 前端控制台["🖥️ 用户界面 (Vue3 + Vite)"]
        F1(Step 1: 本体设定) --> F2(Step 2: 系统初始化) --> F3(Step 3: 沙盘演化) --> F4(Step 4: 报告研判)
    end

    subgraph 后端编排层["⚙️ 后处理引擎 (Flask)"]
        B1((/api/graph))
        B2((/api/simulation))
        B3((/api/report))
        
        B1 -.->|调度参数| B2 -.->|输出数据| B3
    end

    subgraph 核心动力域["🔋 外部技术栈依赖"]
        E1[LLM 模型<br>逻辑与文字生成引擎]:::external
        E2[(Zep Cloud<br>图谱构建与长时记忆)]:::db
        E3[CAMEL/OASIS<br>智能体沙盘运行时引擎]:::external
    end

    %% 连接
    前端控制台 ==> 后端编排层
    B1 ===> E1 & E2
    B2 ===> E1 & E2 & E3
    B3 ===> E1 & E2 & E3

    class 前端控制台 frontend;
    class 后端编排层 backend;
```

---

## 🔍 5. 核心链路深度透视

MiroFish 有几个非常精妙的技术点，我们用图解剥开看：

### 💡 绝招一：从“冷冰冰图谱”到“活生生角色”

图谱抽取的往往是 `Person` 等无感情的实体节点，MiroFish 神奇的一步在于，**依靠上下文把这些节点“灵魂化”**。

```mermaid
flowchart LR
    A([Zep 提取的静止实体<br>Name / Summary / Label]) --> B{LLM 人设生成工厂}
    C[(Graph 检索关联事实边)] -.->|作为背景线索| B
    B --> D[OASIS Agent 角色卡]
    
    subgraph 角色卡细节
        D1[发帖频率与网络作息习惯]
        D2[MBTI 人格与社会职业背景]
        D3[初始粉丝、Karma值与影响力]
        D4[热衷讨论的专属话题列表]
    end
    D -.映射.-> 角色卡细节
    
    style B fill:#ec4899,color:#fff;
    style D fill:#f59e0b,color:#fff;
```

### 💡 绝招二：双源互动平台模拟

系统提供的不是干瘪的一对一聊天界面，而是具有特殊性质的公共互联网容器：

```mermaid
flowchart TD
    Agent((所有配置完毕的 Agent 集群))

    Agent ==>|并行投入| Platform1(🐦 Twitter 模式<br>强调广度传播与快速反应)
    Agent ==>|并行投入| Platform2(👽 Reddit 模式<br>强调深度讨论与情绪踩赞)

    subgraph Twitter环境 [动作空间]
        T1(发短推文) --- T2(跟帖 / 转发) --- T3(点赞)
    end
    
    subgraph Reddit环境 [动作空间]
        R1(发长文组) --- R2(评论 / 踩赞) --- R3(搜索浏览)
    end

    Platform1 -.约束.-> Twitter环境
    Platform2 -.约束.-> Reddit环境

    Twitter环境 ==输出==> TLog[actions.jsonl]
    Reddit环境 ==输出==> RLog[actions.jsonl]
    
    TLog & RLog ==> View((向前端推送动态时间线信息流))
    
    style Platform1 fill:#0ea5e9,color:#fff;
    style Platform2 fill:#f97316,color:#fff;
```

### 💡 绝招三：动态反写，演化的世界记忆

传统多智能体跑完对话即结束，MiroFish 会把沙盘期间发生的核心事件用自然语言写回到图谱库中。

```mermaid
sequenceDiagram
    participant S as 沙盘模拟环境
    participant L as 运行日志引擎
    participant Z as Zep 长时图谱数据库
    participant R as ReACT 报告执行器

    S->>L: 运行时：Agent A 痛骂了 Agent B 的发帖
    L->>Z: 后台静默：生成自然语言片段「A与B发生激烈对抗」，并打出新边
    S->>L: 运行时：某边缘话题被广泛转发
    L->>Z: 后台静默：将该“热点事件”作为新实体节点入库
    Note over Z,R: 注意：图谱在这段时间内发生了“生命演进”
    Z-->>R: RAG 生成研报时，拉取到的是已经发生改变后的世界！
```

### 💡 绝招四：不只是“随口瞎编”的分析报告

报告撰写不是依靠一次提示词盲写，而是使用 ReAct 工具智能体模式，允许其在撰写章节时**使用检索工具去独立搜证**。

```mermaid
flowchart LR
    Task[接收报告推演命题] --> Outline[规划报告宏观大纲]
    Outline --> Write[按章节循环生成]
    
    Write <--> Tool1[Insight Forge 引擎深度挖掘]
    Write <--> Tool2[全景视角多维特征检索]
    Write <--> Tool3[Agent 直接线上采访口述]
    
    Write --> FinalOutput[带有强逻辑佐证且格式规范的数字研报]
```

---

## 🚀 6. 综合评定结语

如果将 MiroFish 的底层逻辑完全剥开，最客观的评价在于：

> [!TIP]
> **它的核心壁垒和价值锚点，不在于点亮了某种深不可测的基础算法科技树，而在于展现了出类拔萃的“工程化架构设计与产品流程化封装能力”。**

- **极强的表现张力**：非常适合用来做项目申报演示、拉取投资或企业内部创新 PoC。它成功把抽象的推理机制降维成了一套**全图景可视化的互动工作台**。
- **重构数字沙盘体感**：从底层材料清洗，到自动编织角色社会属性，再到双平台并列试炼，形成了一个强自洽、高感观的平行测试沙盒。
- **架构最佳实践**：想要学习这类 AI 应用，不应单纯研究它调用的 prompt，而要去临摹它的宏观引擎流水线——即「`Schema自由推断` 👉 `Graph图谱人偶制备` 👉 `沙盘剧场引擎管理` 👉 `演化轨迹记忆沉淀`」。

---

## 📂 附：关键源码导航树

想深入阅读它的同学，可以直接按图索骥：

```text
📦 MiroFish 核心源码拆解图谱
├── 🚀 /backend/app/
│   ├── api/
│   │   ├── graph.py        # [第一站] REST API：本体生成与建图调度
│   │   ├── simulation.py   # [第二站] REST API：环境参数计算与沙盘下发
│   │   └── report.py       # [第三站] REST API：ReAct 报告总撰写
│   └── services/
│       ├── ontology_generator.py      # LLM 驱动：基于材料自动捏制分类大纲
│       ├── oasis_profile_generator.py # 核心资产：为干瘪节点注入虚拟人格与生命力
│       ├── simulation_runner.py       # 通信总控：与外部 CAMEL 引擎的执行器联通
│       └── zep_graph_memory_updater.py # 惊艳一子：沙盘演进轨迹反写图谱核心策略
└── 🖥️ /frontend/src/
    └── components/
        ├── Step1GraphBuild.vue   # （前端组件）高配全景知识图谱动效画布
        ├── Step3Simulation.vue   # （前端组件）模拟推特与 Reddit 信息流滚屏
        └── Step4Report.vue       # （前端组件）全仿真终局推演报表打字机展示
```
