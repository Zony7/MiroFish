"""
MimoRoot 诊断专家角色定义
当前版本只提供静态角色配置，后续可演进为真正的多 Agent 编排。
"""

from dataclasses import dataclass, asdict
from typing import Dict, List


@dataclass
class DiagnosisAgentSpec:
    """诊断专家角色定义"""

    name: str
    responsibility: str
    focus_entities: List[str]
    output_contract: str

    def to_dict(self) -> Dict[str, object]:
        return asdict(self)


def get_default_diagnosis_agents() -> List[DiagnosisAgentSpec]:
    """返回 MimoRoot 第一版默认诊断角色"""
    return [
        DiagnosisAgentSpec(
            name="TelemetryAgent",
            responsibility="分析指标波动、告警级联和时间窗口内的异常变化。",
            focus_entities=["Alarm", "MetricAnomaly", "Service", "InfrastructureResource"],
            output_contract="输出关键指标异常摘要和最可能的异常起点。",
        ),
        DiagnosisAgentSpec(
            name="LogAgent",
            responsibility="聚类错误日志模式，识别异常簇与爆发窗口。",
            focus_entities=["LogPattern", "Service", "Incident"],
            output_contract="输出异常日志签名、爆发时间和受影响服务。",
        ),
        DiagnosisAgentSpec(
            name="TraceAgent",
            responsibility="分析调用链错误传播、慢调用和超时节点。",
            focus_entities=["TraceGroup", "Service"],
            output_contract="输出链路断点、慢点以及可能的传播路径。",
        ),
        DiagnosisAgentSpec(
            name="ChangeAgent",
            responsibility="对齐部署、配置和云侧变更事件，评估时间相关性。",
            focus_entities=["Deployment", "ConfigChange", "ActionTrailEvent"],
            output_contract="输出变更候选列表及其与异常时间的相关性。",
        ),
        DiagnosisAgentSpec(
            name="HistoryAgent",
            responsibility="召回相似历史故障，为根因候选提供先验。",
            focus_entities=["HistoricalCase", "Incident"],
            output_contract="输出相似案例、相似原因和参考处置动作。",
        ),
        DiagnosisAgentSpec(
            name="VerifierAgent",
            responsibility="综合证据与反证，对根因候选做排序和置信度校验。",
            focus_entities=["RootCauseHypothesis", "Incident", "ImpactScope"],
            output_contract="输出 Top-K 根因候选及每个候选的支持证据摘要。",
        ),
    ]

