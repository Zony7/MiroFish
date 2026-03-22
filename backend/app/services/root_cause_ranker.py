"""
MimoRoot 根因候选排序器
采用规则 + 关键词 + 证据加权的轻量排序方案，覆盖文本 dossier 常见故障模式。
"""

from typing import Dict, List


class RootCauseRanker:
    """根因候选排序器"""

    CHANGE_KEYWORDS = ["发布", "回滚", "deploy", "灰度", "变更", "config", "配置"]
    DEPENDENCY_KEYWORDS = ["redis", "rds", "mysql", "mq", "slb", "gateway", "dns", "连接池"]
    TRAFFIC_KEYWORDS = ["5xx", "错误率", "大面积", "不可用", "流量", "超时", "timeout"]
    RETRY_KEYWORDS = ["重试", "熔断", "限流", "雪崩", "放大"]
    NETWORK_KEYWORDS = ["dns", "coredns", "解析", "连接重置", "network", "vpc", "slb", "health check"]
    CAPACITY_KEYWORDS = ["cpu", "内存", "连接数", "max_connections", "满载", "容量", "backlog", "积压"]
    PERMISSION_KEYWORDS = ["accessdenied", "鉴权", "token", "sts", "policy", "权限", "ram", "signature"]
    QUEUE_KEYWORDS = ["rocketmq", "mq", "消费延迟", "积压", "lag", "backlog"]

    def rank(self, incident_summary: str, evidence: List[Dict[str, object]]) -> List[Dict[str, object]]:
        """生成并排序根因候选"""
        summary = (incident_summary or "").lower()

        candidates = [
            self._candidate_change_regression(summary, evidence),
            self._candidate_dependency_failure(summary, evidence),
            self._candidate_network_or_discovery(summary, evidence),
            self._candidate_capacity_exhaustion(summary, evidence),
            self._candidate_permission_regression(summary, evidence),
            self._candidate_queue_backpressure(summary, evidence),
            self._candidate_retry_storm(summary, evidence),
        ]

        ranked = sorted(candidates, key=lambda item: item["confidence"], reverse=True)
        for index, item in enumerate(ranked, start=1):
            item["rank"] = index
        return ranked[:5]

    def _candidate_change_regression(self, summary: str, evidence: List[Dict[str, object]]) -> Dict[str, object]:
        score = 0.42
        if any(keyword in summary for keyword in self.CHANGE_KEYWORDS):
            score += 0.28
        if self._has_evidence(evidence, "historical_documents"):
            score += 0.06
        if self._has_evidence(evidence, "change_window"):
            score += 0.10
        if self._has_evidence(evidence, "alarm_signal"):
            score += 0.03
        score = min(score, 0.95)

        return {
            "rank": 0,
            "title": "近期变更引入配置或版本回归",
            "confidence": round(score, 2),
            "candidate_type": "deployment_or_config_change",
            "rule_evidence_score": round(min(score + 0.03, 1.0), 2),
            "temporal_anomaly_score": 0.74 if any(keyword in summary for keyword in self.CHANGE_KEYWORDS) else 0.48,
            "evidence_summary": "建议优先对齐最近 30 分钟内的发布、配置和云侧变更窗口，确认是否存在版本回归或参数错误。",
        }

    def _candidate_dependency_failure(self, summary: str, evidence: List[Dict[str, object]]) -> Dict[str, object]:
        score = 0.46
        if any(keyword in summary for keyword in self.DEPENDENCY_KEYWORDS):
            score += 0.26
        if any(keyword in summary for keyword in self.TRAFFIC_KEYWORDS):
            score += 0.08
        if self._has_evidence(evidence, "graph_context"):
            score += 0.05
        if self._has_evidence(evidence, "trace_anomaly"):
            score += 0.06
        if self._has_evidence(evidence, "topology_context"):
            score += 0.04
        score = min(score, 0.95)

        return {
            "rank": 0,
            "title": "下游依赖资源异常或共享基础设施故障",
            "confidence": round(score, 2),
            "candidate_type": "dependency_resource_failure",
            "rule_evidence_score": round(min(score + 0.02, 1.0), 2),
            "topology_impact_score": 0.79 if any(keyword in summary for keyword in self.DEPENDENCY_KEYWORDS) else 0.57,
            "evidence_summary": "若 incident 涉及 Redis、RDS、SLB、Gateway 或连接超时，应优先检查共享依赖是否触发了连锁影响。",
        }

    def _candidate_network_or_discovery(self, summary: str, evidence: List[Dict[str, object]]) -> Dict[str, object]:
        score = 0.28
        if any(keyword in summary for keyword in self.NETWORK_KEYWORDS):
            score += 0.34
        if self._has_evidence(evidence, "network_signal"):
            score += 0.16
        if self._has_evidence(evidence, "topology_context"):
            score += 0.05
        if self._has_evidence(evidence, "trace_anomaly"):
            score += 0.04
        score = min(score, 0.93)

        return {
            "rank": 0,
            "title": "服务发现、DNS 或网络路径异常",
            "confidence": round(score, 2),
            "candidate_type": "service_discovery_or_network",
            "rule_evidence_score": round(min(score + 0.02, 1.0), 2),
            "topology_impact_score": 0.76 if any(keyword in summary for keyword in self.NETWORK_KEYWORDS) else 0.52,
            "evidence_summary": "若材料中出现 CoreDNS、域名解析失败、SLB 健康检查抖动或连接重置，应优先检查服务发现和网络路径。",
        }

    def _candidate_capacity_exhaustion(self, summary: str, evidence: List[Dict[str, object]]) -> Dict[str, object]:
        score = 0.31
        if any(keyword in summary for keyword in self.CAPACITY_KEYWORDS):
            score += 0.28
        if self._has_evidence(evidence, "alarm_signal"):
            score += 0.08
        if self._has_evidence(evidence, "impact_signal"):
            score += 0.05
        if self._has_evidence(evidence, "queue_backlog"):
            score += 0.06
        score = min(score, 0.91)

        return {
            "rank": 0,
            "title": "容量耗尽、连接池打满或突发流量触发资源瓶颈",
            "confidence": round(score, 2),
            "candidate_type": "capacity_or_traffic_exhaustion",
            "rule_evidence_score": round(min(score + 0.03, 1.0), 2),
            "topology_impact_score": 0.72,
            "evidence_summary": "若故障前出现流量峰值、CPU 飙升、连接数触顶或 backlog 积压，应优先排查容量与限流策略。",
        }

    def _candidate_permission_regression(self, summary: str, evidence: List[Dict[str, object]]) -> Dict[str, object]:
        score = 0.22
        if any(keyword in summary for keyword in self.PERMISSION_KEYWORDS):
            score += 0.38
        if self._has_evidence(evidence, "permission_signal"):
            score += 0.22
        if self._has_evidence(evidence, "change_window"):
            score += 0.05
        score = min(score, 0.9)

        return {
            "rank": 0,
            "title": "权限、凭证或策略配置回归",
            "confidence": round(score, 2),
            "candidate_type": "permission_or_credentials_regression",
            "rule_evidence_score": round(min(score + 0.02, 1.0), 2),
            "topology_impact_score": 0.55,
            "evidence_summary": "若报错集中在 AccessDenied、STS token、RAM policy 或签名校验，应优先核对权限和临时凭证链路。",
        }

    def _candidate_queue_backpressure(self, summary: str, evidence: List[Dict[str, object]]) -> Dict[str, object]:
        score = 0.24
        if any(keyword in summary for keyword in self.QUEUE_KEYWORDS):
            score += 0.31
        if self._has_evidence(evidence, "queue_backlog"):
            score += 0.2
        if self._has_evidence(evidence, "mitigation_action"):
            score += 0.03
        score = min(score, 0.9)

        return {
            "rank": 0,
            "title": "异步链路积压导致回压扩散",
            "confidence": round(score, 2),
            "candidate_type": "async_backlog_or_backpressure",
            "rule_evidence_score": round(min(score + 0.02, 1.0), 2),
            "topology_impact_score": 0.69,
            "evidence_summary": "若 RocketMQ / 消费队列存在 backlog 或重试堆积，应优先确认异步消费者是否成为瓶颈。",
        }

    def _candidate_retry_storm(self, summary: str, evidence: List[Dict[str, object]]) -> Dict[str, object]:
        score = 0.34
        if any(keyword in summary for keyword in self.RETRY_KEYWORDS):
            score += 0.22
        if any(keyword in summary for keyword in self.TRAFFIC_KEYWORDS):
            score += 0.12
        if self._has_evidence(evidence, "incident_summary"):
            score += 0.04
        if self._has_evidence(evidence, "log_pattern"):
            score += 0.05
        if self._has_evidence(evidence, "queue_backlog"):
            score += 0.03
        score = min(score, 0.90)

        return {
            "rank": 0,
            "title": "应用重试放大或熔断/限流策略失效",
            "confidence": round(score, 2),
            "candidate_type": "application_retry_storm",
            "rule_evidence_score": round(min(score + 0.01, 1.0), 2),
            "topology_impact_score": 0.68,
            "evidence_summary": "若入口错误率快速抬升而底层资源并未完全失效，需排查上游重试、熔断和限流策略是否放大了局部异常。",
        }

    def _has_evidence(self, evidence: List[Dict[str, object]], evidence_type: str) -> bool:
        return any(item.get("evidence_type") == evidence_type for item in evidence)
