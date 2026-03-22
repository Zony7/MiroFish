"""
阿里云样例数据接入器
第一版先支持本地样例包读取与标准化，后续再替换为真实 API 接入。
"""

from __future__ import annotations

import json
import os
from typing import Any, Dict, List


class AliyunIngestor:
    """阿里云样例数据接入器"""

    SAMPLE_ROOT = os.path.abspath(
        os.path.join(os.path.dirname(__file__), "../../sample_data/mimoroot")
    )

    REQUIRED_FILES = [
        "incident_context.json",
        "cloudmonitor.json",
        "arms_traces.json",
        "sls_logs.json",
        "actiontrail.json",
        "topology.json",
    ]

    def list_sample_bundles(self) -> List[Dict[str, Any]]:
        """列出本地可用样例包"""
        if not os.path.exists(self.SAMPLE_ROOT):
            return []

        bundles: List[Dict[str, Any]] = []
        for bundle_name in sorted(os.listdir(self.SAMPLE_ROOT)):
            bundle_dir = os.path.join(self.SAMPLE_ROOT, bundle_name)
            if not os.path.isdir(bundle_dir):
                continue

            meta = self._safe_load_json(os.path.join(bundle_dir, "incident_context.json"))
            bundles.append(
                {
                    "bundle_name": bundle_name,
                    "title": meta.get("title", bundle_name),
                    "summary": meta.get("summary", ""),
                    "available_files": self._existing_files(bundle_dir),
                }
            )
        return bundles

    def load_sample_bundle(self, bundle_name: str) -> Dict[str, Any]:
        """读取样例包原始数据"""
        bundle_dir = os.path.join(self.SAMPLE_ROOT, bundle_name)
        if not os.path.isdir(bundle_dir):
            raise ValueError(f"样例数据包不存在: {bundle_name}")

        payload: Dict[str, Any] = {"bundle_name": bundle_name}
        for filename in self.REQUIRED_FILES:
            payload[filename.replace(".json", "")] = self._safe_load_json(os.path.join(bundle_dir, filename))
        return payload

    def normalize_bundle(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        """将原始样例数据标准化为 diagnosis 可消费结构"""
        incident = payload.get("incident_context", {})
        events: List[Dict[str, Any]] = []

        cloudmonitor = payload.get("cloudmonitor", {})
        for alarm in cloudmonitor.get("alarms", []):
            events.append(
                {
                    "event_id": alarm["alarm_id"],
                    "event_type": "alarm",
                    "source": "cloudmonitor",
                    "severity": alarm.get("severity", "medium"),
                    "resource_id": alarm.get("resource_id", ""),
                    "service": alarm.get("service", ""),
                    "timestamp": alarm.get("trigger_time", ""),
                    "summary": f"{alarm.get('alarm_name')} 触发，当前值 {alarm.get('current_value')}，阈值 {alarm.get('threshold')}",
                    "payload": alarm,
                }
            )

        for anomaly in cloudmonitor.get("metric_anomalies", []):
            events.append(
                {
                    "event_id": anomaly["anomaly_id"],
                    "event_type": "metric_anomaly",
                    "source": "cloudmonitor",
                    "severity": anomaly.get("severity", "medium"),
                    "resource_id": anomaly.get("resource_id", ""),
                    "service": anomaly.get("service", ""),
                    "timestamp": anomaly.get("observed_at", ""),
                    "summary": (
                        f"{anomaly.get('metric_name')} 出现异常，观察值 {anomaly.get('observed_value')}，"
                        f"基线 {anomaly.get('baseline_value')}"
                    ),
                    "payload": anomaly,
                }
            )

        arms = payload.get("arms_traces", {})
        for trace in arms.get("trace_groups", []):
            events.append(
                {
                    "event_id": trace["trace_group_id"],
                    "event_type": "trace_anomaly",
                    "source": "arms",
                    "severity": trace.get("severity", "medium"),
                    "resource_id": trace.get("downstream_resource_id", ""),
                    "service": trace.get("service", ""),
                    "timestamp": trace.get("observed_at", ""),
                    "summary": (
                        f"TraceGroup {trace.get('trace_group_name')} 出现超时/慢调用，"
                        f"p95={trace.get('p95_latency_ms')}ms，timeout_rate={trace.get('timeout_rate')}"
                    ),
                    "payload": trace,
                }
            )

        sls = payload.get("sls_logs", {})
        for pattern in sls.get("log_patterns", []):
            events.append(
                {
                    "event_id": pattern["pattern_id"],
                    "event_type": "log_pattern",
                    "source": "sls",
                    "severity": pattern.get("severity", "medium"),
                    "resource_id": pattern.get("resource_id", ""),
                    "service": pattern.get("service", ""),
                    "timestamp": pattern.get("first_seen_at", ""),
                    "summary": (
                        f"日志模式 {pattern.get('pattern_name')} 爆发，count={pattern.get('count')}，"
                        f"signature={pattern.get('error_signature')}"
                    ),
                    "payload": pattern,
                }
            )

        actiontrail = payload.get("actiontrail", {})
        for change in actiontrail.get("change_events", []):
            events.append(
                {
                    "event_id": change["change_id"],
                    "event_type": "change_window",
                    "source": "actiontrail",
                    "severity": change.get("severity", "medium"),
                    "resource_id": change.get("target_resource_id", ""),
                    "service": change.get("service", ""),
                    "timestamp": change.get("changed_at", ""),
                    "summary": (
                        f"{change.get('change_type')} 变更发生在 {change.get('changed_at')}，"
                        f"operator={change.get('operator')}"
                    ),
                    "payload": change,
                }
            )

        topology = payload.get("topology", {})
        return {
            "bundle_name": payload.get("bundle_name"),
            "incident_context": incident,
            "events": events,
            "topology": topology,
            "data_sources": ["cloudmonitor", "arms", "sls", "actiontrail", "topology"],
        }

    def _existing_files(self, bundle_dir: str) -> List[str]:
        return [filename for filename in self.REQUIRED_FILES if os.path.exists(os.path.join(bundle_dir, filename))]

    def _safe_load_json(self, path: str) -> Dict[str, Any]:
        if not os.path.exists(path):
            return {}
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)

