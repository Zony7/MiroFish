"""
诊断证据抽取器
将标准化事件转换为 diagnosis 可消费的 evidence 对象。
"""

from typing import Any, Dict, List


class EvidenceExtractor:
    """诊断证据抽取器"""

    SEVERITY_WEIGHT = {
        "critical": 0.92,
        "high": 0.82,
        "medium": 0.64,
        "low": 0.46,
    }

    EVENT_TO_EVIDENCE = {
        "alarm": "alarm_signal",
        "metric_anomaly": "metric_anomaly",
        "trace_anomaly": "trace_anomaly",
        "log_pattern": "log_pattern",
        "change_window": "change_window",
    }

    def extract(self, normalized_bundle: Dict[str, Any], incident_summary: str) -> List[Dict[str, Any]]:
        """从标准化样例数据抽取 evidence"""
        evidence: List[Dict[str, Any]] = []

        if incident_summary:
            evidence.append(
                {
                    "evidence_type": "incident_summary",
                    "summary": incident_summary,
                    "weight": 0.45,
                    "direction": "support",
                }
            )

        for event in normalized_bundle.get("events", []):
            evidence_type = self.EVENT_TO_EVIDENCE.get(event.get("event_type"), "generic_signal")
            evidence.append(
                {
                    "evidence_id": event.get("event_id"),
                    "evidence_type": evidence_type,
                    "summary": event.get("summary", ""),
                    "source": event.get("source", ""),
                    "service": event.get("service", ""),
                    "resource_id": event.get("resource_id", ""),
                    "observed_at": event.get("timestamp", ""),
                    "weight": self.SEVERITY_WEIGHT.get(event.get("severity", "medium"), 0.55),
                    "direction": "support",
                }
            )

        topology = normalized_bundle.get("topology", {})
        services = topology.get("services", [])
        dependencies = topology.get("dependencies", [])
        if services or dependencies:
            evidence.append(
                {
                    "evidence_type": "topology_context",
                    "summary": (
                        f"已加载拓扑上下文：services={len(services)}，dependencies={len(dependencies)}，"
                        "可用于依赖链和 blast radius 评估。"
                    ),
                    "weight": 0.58,
                    "direction": "support",
                }
            )

        return evidence

