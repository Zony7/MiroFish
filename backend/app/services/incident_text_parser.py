"""
故障 dossier 文本解析器
将 Markdown / 纯文本故障材料转成结构化上下文和证据对象。
"""

from __future__ import annotations

import re
from typing import Any, Dict, List


class IncidentTextParser:
    """面向故障诊断场景的轻量文本解析器"""

    SECTION_ALIASES = {
        "summary": ["事件摘要", "故障摘要", "摘要", "summary", "incident summary", "事件描述"],
        "impact": ["影响范围", "影响面", "用户影响", "业务影响", "impact"],
        "timeline": ["时间线", "timeline", "演进过程"],
        "signals": ["观测信号", "监控信号", "告警与日志", "signals", "symptoms", "现象", "症状"],
        "changes": ["近期变更", "变更信息", "变更记录", "changes", "recent changes"],
        "topology": ["系统拓扑", "依赖关系", "上下游", "topology", "dependencies"],
        "hypotheses": ["初步判断", "可能根因", "根因候选", "hypotheses", "root cause"],
        "actions": ["已执行动作", "处置动作", "恢复动作", "actions", "mitigation"],
        "goal": ["诊断目标", "分析目标", "goal"],
    }

    TITLE_PATTERN = re.compile(r"^#\s+(.+?)\s*$")
    HEADING_PATTERN = re.compile(r"^#{2,6}\s+(.+?)\s*$")
    BULLET_PATTERN = re.compile(r"^\s*(?:[-*+]|\d+\.)\s+(.*\S)\s*$")
    INLINE_TIME_PATTERN = re.compile(r"(?<!\d)(\d{1,2}:\d{2})(?!\d)")

    IMPACT_P1_KEYWORDS = ["全站", "核心链路", "支付失败", "下单失败", "登录失败", "大面积", "不可用", "跨地域"]
    IMPACT_P2_KEYWORDS = ["超时", "延迟", "局部", "积压", "抖动", "失败率升高"]
    KNOWN_SERVICES = [
        "api-gateway",
        "gateway",
        "order-service",
        "payment-service",
        "inventory-service",
        "user-service",
        "trade-service",
        "notify-service",
        "search-service",
        "worker",
        "scheduler",
        "slb",
        "alb",
        "ecs",
        "redis",
        "tair",
        "rds",
        "rocketmq",
        "mq",
        "ack",
        "coredns",
        "oss",
        "sts",
        "arm",
        "arms",
        "cloudmonitor",
    ]

    def parse_text(self, text: str) -> Dict[str, Any]:
        """解析 Markdown / 纯文本，返回结构化 sections"""
        normalized = self._normalize_text(text)
        lines = normalized.splitlines()

        title = ""
        introduction_lines: List[str] = []
        sections: Dict[str, str] = {}
        current_section = "introduction"
        buffer: List[str] = []

        def flush_buffer() -> None:
            content = "\n".join(buffer).strip()
            if content:
                existing = sections.get(current_section, "")
                sections[current_section] = f"{existing}\n{content}".strip() if existing else content
            buffer.clear()

        for line in lines:
            stripped = line.strip()
            title_match = self.TITLE_PATTERN.match(stripped)
            if title_match and not title:
                title = title_match.group(1).strip()
                continue

            heading_match = self.HEADING_PATTERN.match(stripped)
            if heading_match:
                flush_buffer()
                current_section = self._normalize_heading(heading_match.group(1))
                continue

            if current_section == "introduction":
                introduction_lines.append(line)
            buffer.append(line)

        flush_buffer()

        if not title:
            first_content_line = next((line.strip() for line in lines if line.strip()), "未命名故障")
            title = first_content_line[:80]

        parsed = {
            "title": title,
            "sections": sections,
            "introduction": "\n".join(introduction_lines).strip(),
        }
        parsed["context"] = self.build_context(parsed)
        return parsed

    def build_context(self, parsed: Dict[str, Any]) -> Dict[str, Any]:
        """从解析结果提取 diagnosis 上下文"""
        sections = parsed.get("sections", {})
        title = parsed.get("title", "未命名故障")
        summary = self._first_meaningful_text(sections.get("summary")) or self._first_meaningful_text(parsed.get("introduction"))
        impact = self._first_meaningful_text(sections.get("impact"))
        diagnosis_goal = self._first_meaningful_text(sections.get("goal"))
        if not diagnosis_goal:
            diagnosis_goal = "判断当前故障严重度、给出最可能根因，并预测未来 30 分钟影响扩散趋势。"

        combined_text = "\n".join(
            [title, summary or "", impact or "", sections.get("signals", ""), sections.get("changes", "")]
        )

        return {
            "incident_title": title,
            "incident_summary": summary or "",
            "impact_summary": impact or "",
            "diagnosis_goal": diagnosis_goal,
            "severity_hint": self._infer_severity_hint(combined_text),
            "services": self._extract_services("\n".join([combined_text, sections.get("topology", "")])),
            "timeline": self._extract_points(sections.get("timeline", "")),
        }

    def extract_evidence(self, parsed: Dict[str, Any]) -> List[Dict[str, Any]]:
        """从 dossier 解析结果抽取 evidence"""
        sections = parsed.get("sections", {})
        context = parsed.get("context", {})
        evidence: List[Dict[str, Any]] = []

        if context.get("incident_summary"):
            evidence.append(
                {
                    "evidence_type": "incident_summary",
                    "summary": context["incident_summary"],
                    "weight": 0.52,
                    "direction": "support",
                }
            )

        if context.get("impact_summary"):
            evidence.append(
                {
                    "evidence_type": "impact_signal",
                    "summary": context["impact_summary"],
                    "weight": 0.74,
                    "direction": "support",
                }
            )

        for item in self._extract_points(sections.get("timeline", "")):
            event_type = "timeline_signal"
            if self._contains_keywords(item, ["发布", "灰度", "配置", "回滚", "变更", "deploy", "release"]):
                event_type = "change_window"
            evidence.append(
                {
                    "evidence_type": event_type,
                    "summary": item,
                    "weight": 0.58 if event_type == "timeline_signal" else 0.78,
                    "direction": "support",
                }
            )

        for item in self._extract_points(sections.get("signals", "")):
            evidence.append(self._signal_to_evidence(item))

        for item in self._extract_points(sections.get("changes", "")):
            evidence.append(
                {
                    "evidence_type": "change_window",
                    "summary": item,
                    "weight": 0.84,
                    "direction": "support",
                }
            )

        for item in self._extract_points(sections.get("topology", "")):
            evidence.append(
                {
                    "evidence_type": "topology_context",
                    "summary": item,
                    "weight": 0.61,
                    "direction": "support",
                }
            )

        for item in self._extract_points(sections.get("hypotheses", "")):
            evidence.append(
                {
                    "evidence_type": "root_cause_hint",
                    "summary": item,
                    "weight": 0.55,
                    "direction": "support",
                }
            )

        for item in self._extract_points(sections.get("actions", "")):
            evidence.append(
                {
                    "evidence_type": "mitigation_action",
                    "summary": item,
                    "weight": 0.42,
                    "direction": "observe",
                }
            )

        if context.get("services"):
            evidence.append(
                {
                    "evidence_type": "service_context",
                    "summary": f"材料中显式提到的核心服务/资源: {', '.join(context['services'][:8])}",
                    "weight": 0.47,
                    "direction": "support",
                }
            )

        return evidence

    def _signal_to_evidence(self, text: str) -> Dict[str, Any]:
        lowered = text.lower()

        if self._contains_keywords(lowered, ["5xx", "error rate", "错误率", "qps", "cpu", "连接数", "告警", "报警"]):
            evidence_type = "alarm_signal"
            weight = 0.78
        elif self._contains_keywords(lowered, ["trace", "p95", "p99", "span", "latency", "慢调用"]):
            evidence_type = "trace_anomaly"
            weight = 0.76
        elif self._contains_keywords(lowered, ["accessdenied", "signature", "鉴权", "token", "sts", "ram", "policy"]):
            evidence_type = "permission_signal"
            weight = 0.82
        elif self._contains_keywords(lowered, ["dns", "coredns", "域名解析", "name resolution", "slb", "连接重置", "network", "vpc"]):
            evidence_type = "network_signal"
            weight = 0.79
        elif self._contains_keywords(lowered, ["backlog", "lag", "积压", "消费延迟", "rocketmq", "mq"]):
            evidence_type = "queue_backlog"
            weight = 0.77
        elif self._contains_keywords(lowered, ["timeout", "超时", "exception", "异常", "refused", "reset", "i/o timeout"]):
            evidence_type = "log_pattern"
            weight = 0.72
        else:
            evidence_type = "symptom_signal"
            weight = 0.64

        return {
            "evidence_type": evidence_type,
            "summary": text,
            "weight": weight,
            "direction": "support",
        }

    def _normalize_heading(self, heading: str) -> str:
        lowered = heading.strip().lower()
        for key, aliases in self.SECTION_ALIASES.items():
            if lowered == key:
                return key
            if any(lowered == alias.lower() for alias in aliases):
                return key
        return lowered.replace(" ", "_")

    def _normalize_text(self, text: str) -> str:
        text = text.replace("\r\n", "\n").replace("\r", "\n")
        text = re.sub(r"\n{3,}", "\n\n", text)
        return text.strip()

    def _extract_points(self, content: str) -> List[str]:
        if not content:
            return []

        items: List[str] = []
        for raw_line in content.splitlines():
            line = raw_line.strip()
            if not line:
                continue

            bullet_match = self.BULLET_PATTERN.match(line)
            if bullet_match:
                items.append(bullet_match.group(1).strip())
                continue

            if self.INLINE_TIME_PATTERN.search(line):
                items.append(line)
                continue

            if len(line) > 12 and not line.startswith("#"):
                items.append(line)

        deduped: List[str] = []
        seen = set()
        for item in items:
            if item in seen:
                continue
            seen.add(item)
            deduped.append(item)
        return deduped

    def _first_meaningful_text(self, content: str | None) -> str:
        if not content:
            return ""
        for line in content.splitlines():
            candidate = self.BULLET_PATTERN.sub(r"\1", line.strip())
            if candidate:
                return candidate
        return ""

    def _infer_severity_hint(self, text: str) -> str:
        lowered = text.lower()
        if any(keyword in lowered for keyword in [keyword.lower() for keyword in self.IMPACT_P1_KEYWORDS]):
            return "P1"
        if any(keyword in lowered for keyword in [keyword.lower() for keyword in self.IMPACT_P2_KEYWORDS]):
            return "P2"
        return "P3"

    def _extract_services(self, text: str) -> List[str]:
        lowered = text.lower()
        services: List[str] = []

        for item in re.findall(r"`([^`]+)`", text):
            if 2 <= len(item) <= 48 and self._looks_like_service_token(item):
                services.append(item)

        for token in self.KNOWN_SERVICES:
            if token in lowered:
                services.append(token)

        deduped: List[str] = []
        seen = set()
        for service in services:
            normalized = service.strip()
            if not normalized:
                continue
            key = normalized.lower()
            if key in seen:
                continue
            seen.add(key)
            deduped.append(normalized)
        return deduped

    def _looks_like_service_token(self, value: str) -> bool:
        token = value.strip()
        lowered = token.lower()
        if " " in token:
            return False
        if re.fullmatch(r"\d+(?:\.\d+)+", token):
            return False
        return bool(
            re.search(r"(service|gateway|worker|redis|rds|slb|mq|dns|oss|sts|ack|tair|ecs|api)", lowered)
            or "-" in token
            or "_" in token
        )

    def _contains_keywords(self, text: str, keywords: List[str]) -> bool:
        lowered = text.lower()
        return any(keyword.lower() in lowered for keyword in keywords)
