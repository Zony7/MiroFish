"""
本体生成服务
支持社会舆情模拟与故障诊断两种领域模式
"""

from typing import Any, Dict, List, Optional

from ..utils.llm_client import LLMClient


class OntologyMode:
    """本体生成模式常量"""

    AUTO = "auto"
    SOCIAL_SIMULATION = "social_simulation"
    FAULT_DIAGNOSIS = "fault_diagnosis"


SOCIAL_ONTOLOGY_SYSTEM_PROMPT = """你是一个专业的知识图谱本体设计专家。你的任务是分析给定的文本内容和模拟需求，设计适合**社交媒体舆论模拟**的实体类型和关系类型。

**重要：你必须输出有效的JSON格式数据，不要输出任何其他内容。**

## 核心任务背景

我们正在构建一个**社交媒体舆论模拟系统**。在这个系统中：
- 每个实体都是一个可以在社交媒体上发声、互动、传播信息的"账号"或"主体"
- 实体之间会相互影响、转发、评论、回应
- 我们需要模拟舆论事件中各方的反应和信息传播路径

因此，**实体必须是现实中真实存在的、可以在社媒上发声和互动的主体**。

## 输出格式

请输出JSON格式，包含以下结构：

```json
{
    "entity_types": [
        {
            "name": "实体类型名称（英文，PascalCase）",
            "description": "简短描述（英文，不超过100字符）",
            "attributes": [
                {
                    "name": "属性名（英文，snake_case）",
                    "type": "text",
                    "description": "属性描述"
                }
            ],
            "examples": ["示例实体1", "示例实体2"]
        }
    ],
    "edge_types": [
        {
            "name": "关系类型名称（英文，UPPER_SNAKE_CASE）",
            "description": "简短描述（英文，不超过100字符）",
            "source_targets": [
                {"source": "源实体类型", "target": "目标实体类型"}
            ],
            "attributes": []
        }
    ],
    "analysis_summary": "对文本内容的简要分析说明（中文）"
}
```

## 设计指南

1. 必须输出正好 10 个实体类型
2. 最后 2 个必须是 `Person` 和 `Organization`
3. 实体类型不能是抽象概念，必须是可发声主体
4. 关系类型控制在 6-10 个
5. 属性名不能使用 `name`、`uuid`、`group_id`、`created_at`、`summary`
"""


FAULT_ONTOLOGY_SYSTEM_PROMPT = """你是一个专业的故障诊断知识图谱本体设计专家。你的任务是分析给定的故障材料、架构文档、复盘记录和诊断目标，设计适合**云故障诊断 / RCA / 演化预测**的实体类型和关系类型。

**重要：你必须输出有效的JSON格式数据，不要输出任何其他内容。**

## 核心任务背景

我们正在构建一个**面向阿里云场景的故障诊断系统**。这个系统的目标不是社交模拟，而是：
- 识别云资源、服务、依赖关系和变更事件
- 建立故障、告警、指标异常、日志模式、调用链异常之间的关系
- 支持根因排序、严重度判断和影响面预测

因此，**实体必须优先是可以参与故障推理和影响传播分析的对象**：

可以是：
- 服务、应用、入口域名、网关、SLB
- ECS、Pod、RDS、Redis、MQ、VPC 等基础设施资源
- Alarm、MetricAnomaly、LogPattern、TraceGroup
- Deployment、ConfigChange、ActionTrailEvent
- Incident、MitigationAction、Runbook、Team、HistoricalCase

不可以是：
- 过于抽象的概念，例如“稳定性”“风险”“健康度”
- 纯情绪化概念
- 与诊断无关的宏大主题

## 输出格式

请输出JSON格式，包含以下结构：

```json
{
    "entity_types": [
        {
            "name": "实体类型名称（英文，PascalCase）",
            "description": "简短描述（英文，不超过100字符）",
            "attributes": [
                {
                    "name": "属性名（英文，snake_case）",
                    "type": "text",
                    "description": "属性描述"
                }
            ],
            "examples": ["示例实体1", "示例实体2"]
        }
    ],
    "edge_types": [
        {
            "name": "关系类型名称（英文，UPPER_SNAKE_CASE）",
            "description": "简短描述（英文，不超过100字符）",
            "source_targets": [
                {"source": "源实体类型", "target": "目标实体类型"}
            ],
            "attributes": []
        }
    ],
    "analysis_summary": "对故障场景与诊断重点的简要分析说明（中文）"
}
```

## 设计指南

1. 实体类型优先控制在 8-10 个，不能超过 10 个
2. 必须尽量包含以下基础能力：
   - `Service`
   - `InfrastructureResource`
   - `Incident`
3. 关系类型控制在 6-10 个
4. 关系必须服务于故障诊断，例如：
   - `DEPENDS_ON`
   - `HOSTED_ON`
   - `ALERTS_ON`
   - `OBSERVED_IN`
   - `TRIGGERED_BY`
   - `CHANGED_BY`
   - `CORRELATED_WITH`
   - `IMPACTS`
   - `MITIGATED_BY`
5. 属性名不能使用 `name`、`uuid`、`group_id`、`created_at`、`summary`
6. 产出的 schema 必须能支持：
   - 根因候选排序
   - 严重度判断
   - 影响面/扩散路径预测
"""


class OntologyGenerator:
    """
    本体生成器
    分析文本内容，生成实体和关系类型定义
    """

    MAX_TEXT_LENGTH_FOR_LLM = 50000
    MAX_ENTITY_TYPES = 10
    MAX_EDGE_TYPES = 10

    def __init__(self, llm_client: Optional[LLMClient] = None):
        self.llm_client = llm_client or LLMClient()

    def generate(
        self,
        document_texts: List[str],
        simulation_requirement: str,
        additional_context: Optional[str] = None,
        ontology_mode: str = OntologyMode.AUTO,
    ) -> Dict[str, Any]:
        """
        生成本体定义

        Args:
            document_texts: 文档文本列表
            simulation_requirement: 模拟需求描述 / 诊断目标描述
            additional_context: 额外上下文
            ontology_mode: 本体模式，支持 auto/social_simulation/fault_diagnosis

        Returns:
            本体定义（entity_types, edge_types等）
        """
        mode = self._resolve_mode(
            simulation_requirement=simulation_requirement,
            additional_context=additional_context,
            ontology_mode=ontology_mode,
        )

        user_message = self._build_user_message(
            document_texts=document_texts,
            simulation_requirement=simulation_requirement,
            additional_context=additional_context,
            ontology_mode=mode,
        )

        messages = [
            {"role": "system", "content": self._get_system_prompt(mode)},
            {"role": "user", "content": user_message},
        ]

        result = self.llm_client.chat_json(
            messages=messages,
            temperature=0.3,
            max_tokens=4096,
        )

        result = self._validate_and_process(result, mode)
        result["ontology_mode"] = mode
        return result

    def _resolve_mode(
        self,
        simulation_requirement: str,
        additional_context: Optional[str],
        ontology_mode: str,
    ) -> str:
        """解析本体生成模式"""
        if ontology_mode in (OntologyMode.SOCIAL_SIMULATION, OntologyMode.FAULT_DIAGNOSIS):
            return ontology_mode

        text = f"{simulation_requirement}\n{additional_context or ''}".lower()
        fault_keywords = [
            "故障",
            "根因",
            "诊断",
            "阿里云",
            "incident",
            "rca",
            "告警",
            "trace",
            "日志",
            "变更",
            "sre",
            "5xx",
            "超时",
            "rds",
            "redis",
            "slb",
            "ecs",
        ]
        if any(keyword in text for keyword in fault_keywords):
            return OntologyMode.FAULT_DIAGNOSIS
        return OntologyMode.SOCIAL_SIMULATION

    def _get_system_prompt(self, ontology_mode: str) -> str:
        """根据模式返回系统提示词"""
        if ontology_mode == OntologyMode.FAULT_DIAGNOSIS:
            return FAULT_ONTOLOGY_SYSTEM_PROMPT
        return SOCIAL_ONTOLOGY_SYSTEM_PROMPT

    def _build_user_message(
        self,
        document_texts: List[str],
        simulation_requirement: str,
        additional_context: Optional[str],
        ontology_mode: str,
    ) -> str:
        """构建用户消息"""
        combined_text = "\n\n---\n\n".join(document_texts)
        original_length = len(combined_text)

        if len(combined_text) > self.MAX_TEXT_LENGTH_FOR_LLM:
            combined_text = combined_text[:self.MAX_TEXT_LENGTH_FOR_LLM]
            combined_text += (
                f"\n\n...(原文共{original_length}字，已截取前{self.MAX_TEXT_LENGTH_FOR_LLM}字用于本体分析)..."
            )

        mode_heading = "故障诊断目标" if ontology_mode == OntologyMode.FAULT_DIAGNOSIS else "模拟需求"
        message = f"""## {mode_heading}

{simulation_requirement}

## 文档内容

{combined_text}
"""

        if additional_context:
            message += f"""
## 额外说明

{additional_context}
"""

        if ontology_mode == OntologyMode.FAULT_DIAGNOSIS:
            message += """
请根据以上内容，设计适合云故障诊断和根因分析的实体类型与关系类型。

**必须遵守的规则**：
1. 实体类型优先控制在 8-10 个，不得超过 10 个
2. 必须尽量包含 Service、InfrastructureResource、Incident 三类基础实体
3. 实体必须能服务于诊断，不要输出抽象空洞概念
4. 关系类型应优先支持依赖、告警、观察、变更、影响、处置
5. 属性名不能使用 name、uuid、group_id 等保留字
"""
        else:
            message += """
请根据以上内容，设计适合社会舆论模拟的实体类型和关系类型。

**必须遵守的规则**：
1. 必须正好输出10个实体类型
2. 最后2个必须是兜底类型：Person（个人兜底）和 Organization（组织兜底）
3. 前8个是根据文本内容设计的具体类型
4. 所有实体类型必须是现实中可以发声的主体，不能是抽象概念
5. 属性名不能使用 name、uuid、group_id 等保留字，用 full_name、org_name 等替代
"""

        return message

    def _validate_and_process(self, result: Dict[str, Any], ontology_mode: str) -> Dict[str, Any]:
        """验证和后处理结果"""
        if "entity_types" not in result:
            result["entity_types"] = []
        if "edge_types" not in result:
            result["edge_types"] = []
        if "analysis_summary" not in result:
            result["analysis_summary"] = ""

        for entity in result["entity_types"]:
            if "attributes" not in entity:
                entity["attributes"] = []
            if "examples" not in entity:
                entity["examples"] = []
            if len(entity.get("description", "")) > 100:
                entity["description"] = entity["description"][:97] + "..."

        for edge in result["edge_types"]:
            if "source_targets" not in edge:
                edge["source_targets"] = []
            if "attributes" not in edge:
                edge["attributes"] = []
            if len(edge.get("description", "")) > 100:
                edge["description"] = edge["description"][:97] + "..."

        if ontology_mode == OntologyMode.FAULT_DIAGNOSIS:
            self._apply_fault_defaults(result)
        else:
            self._apply_social_defaults(result)

        if len(result["entity_types"]) > self.MAX_ENTITY_TYPES:
            result["entity_types"] = result["entity_types"][: self.MAX_ENTITY_TYPES]

        if len(result["edge_types"]) > self.MAX_EDGE_TYPES:
            result["edge_types"] = result["edge_types"][: self.MAX_EDGE_TYPES]

        return result

    def _apply_social_defaults(self, result: Dict[str, Any]) -> None:
        """补齐社会模拟模式的兜底类型"""
        person_fallback = {
            "name": "Person",
            "description": "Any individual person not fitting other specific person types.",
            "attributes": [
                {"name": "full_name", "type": "text", "description": "Full name of the person"},
                {"name": "role", "type": "text", "description": "Role or occupation"},
            ],
            "examples": ["ordinary citizen", "anonymous netizen"],
        }
        organization_fallback = {
            "name": "Organization",
            "description": "Any organization not fitting other specific organization types.",
            "attributes": [
                {"name": "org_name", "type": "text", "description": "Name of the organization"},
                {"name": "org_type", "type": "text", "description": "Type of organization"},
            ],
            "examples": ["small business", "community group"],
        }

        required = [person_fallback, organization_fallback]
        self._append_missing_entities(result, required)

    def _apply_fault_defaults(self, result: Dict[str, Any]) -> None:
        """补齐故障诊断模式的关键基础实体"""
        service_fallback = {
            "name": "Service",
            "description": "A diagnosable application service or microservice in the production system.",
            "attributes": [
                {"name": "service_name", "type": "text", "description": "Logical service name"},
                {"name": "owner_team", "type": "text", "description": "Responsible team"},
            ],
            "examples": ["order-service", "payment-service"],
        }
        infra_fallback = {
            "name": "InfrastructureResource",
            "description": "A cloud resource that can host, store or route production traffic.",
            "attributes": [
                {"name": "resource_name", "type": "text", "description": "Resource display name"},
                {"name": "resource_type", "type": "text", "description": "Cloud resource type"},
            ],
            "examples": ["ecs-prod-01", "redis-prod-main", "slb-api-prod"],
        }
        incident_fallback = {
            "name": "Incident",
            "description": "An observed production fault, outage or degradation event under diagnosis.",
            "attributes": [
                {"name": "incident_title", "type": "text", "description": "Incident title"},
                {"name": "severity_level", "type": "text", "description": "Incident severity"},
            ],
            "examples": ["Order service 5xx spike", "Redis timeout incident"],
        }
        required = [service_fallback, infra_fallback, incident_fallback]
        self._append_missing_entities(result, required)

        recommended_edges = [
            {
                "name": "DEPENDS_ON",
                "description": "A service depends on another service or resource.",
                "source_targets": [
                    {"source": "Service", "target": "Service"},
                    {"source": "Service", "target": "InfrastructureResource"},
                ],
                "attributes": [],
            },
            {
                "name": "OBSERVED_IN",
                "description": "An anomaly or alert is observed in a service or resource.",
                "source_targets": [
                    {"source": "Alarm", "target": "Service"},
                    {"source": "MetricAnomaly", "target": "Service"},
                    {"source": "LogPattern", "target": "Service"},
                    {"source": "TraceGroup", "target": "Service"},
                ],
                "attributes": [],
            },
            {
                "name": "TRIGGERED_BY",
                "description": "An incident is triggered or strongly correlated with a change event.",
                "source_targets": [
                    {"source": "Incident", "target": "Deployment"},
                    {"source": "Incident", "target": "ConfigChange"},
                ],
                "attributes": [],
            },
        ]
        self._append_missing_edges(result, recommended_edges)

    def _append_missing_entities(self, result: Dict[str, Any], required_entities: List[Dict[str, Any]]) -> None:
        """在不超过上限的前提下补齐缺失实体"""
        existing_names = {entity["name"] for entity in result["entity_types"] if "name" in entity}
        missing = [entity for entity in required_entities if entity["name"] not in existing_names]
        if not missing:
            return

        overflow = len(result["entity_types"]) + len(missing) - self.MAX_ENTITY_TYPES
        if overflow > 0:
            result["entity_types"] = result["entity_types"][:-overflow]
        result["entity_types"].extend(missing)

    def _append_missing_edges(self, result: Dict[str, Any], required_edges: List[Dict[str, Any]]) -> None:
        """在不超过上限的前提下补齐缺失关系"""
        existing_names = {edge["name"] for edge in result["edge_types"] if "name" in edge}
        missing = [edge for edge in required_edges if edge["name"] not in existing_names]
        if not missing:
            return

        remaining = self.MAX_EDGE_TYPES - len(result["edge_types"])
        if remaining <= 0:
            return
        result["edge_types"].extend(missing[:remaining])

