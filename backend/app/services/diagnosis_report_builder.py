"""
MimoRoot 诊断报告构建器
第一版使用结构化模板生成 RCA 报告，避免复用未来预测语义的 ReportAgent。
"""

from typing import Dict, List

from ..models.diagnosis import DiagnosisManager


class DiagnosisReportBuilder:
    """诊断报告构建器"""

    REPORT_FILENAME = "report.md"

    def build(self, diagnosis_id: str) -> Dict[str, object]:
        """根据 diagnosis 工件生成 Markdown 报告"""
        diagnosis = DiagnosisManager.get_diagnosis(diagnosis_id)
        if not diagnosis:
            raise ValueError(f"诊断不存在: {diagnosis_id}")

        evidence = DiagnosisManager.get_artifact(diagnosis_id, "evidence.json") or {"items": []}
        hypotheses = DiagnosisManager.get_artifact(diagnosis_id, "hypotheses.json") or {"items": []}
        severity = DiagnosisManager.get_artifact(diagnosis_id, "severity.json") or {}

        markdown = self._to_markdown(
            diagnosis=diagnosis.to_dict(),
            evidence=evidence.get("items", []),
            hypotheses=hypotheses.get("items", []),
            severity=severity,
        )

        DiagnosisManager.save_artifact(
            diagnosis_id,
            self.REPORT_FILENAME.replace(".md", ".json"),
            {
                "diagnosis_id": diagnosis_id,
                "markdown": markdown,
            },
        )

        report_path = DiagnosisManager._get_artifact_path(diagnosis_id, self.REPORT_FILENAME)
        with open(report_path, "w", encoding="utf-8") as f:
            f.write(markdown)

        return {
            "diagnosis_id": diagnosis_id,
            "report_path": report_path,
            "markdown": markdown,
        }

    def _to_markdown(
        self,
        diagnosis: Dict[str, object],
        evidence: List[Dict[str, object]],
        hypotheses: List[Dict[str, object]],
        severity: Dict[str, object],
    ) -> str:
        """组装诊断报告 Markdown"""
        lines: List[str] = []
        lines.append(f"# {diagnosis.get('incident_title') or '故障诊断报告'}")
        lines.append("")
        lines.append(f"> Diagnosis ID: `{diagnosis.get('diagnosis_id')}`")
        lines.append("")

        lines.append("## 事件概览")
        lines.append("")
        lines.append(f"- 当前状态：`{diagnosis.get('status')}` / 阶段：`{diagnosis.get('stage')}`")
        lines.append(f"- 上下文模式：`{diagnosis.get('context_mode', 'project_text')}`")
        lines.append(f"- 图谱 ID：`{diagnosis.get('graph_id') or 'not_built'}`")
        lines.append(f"- 诊断目标：{diagnosis.get('diagnosis_goal') or '未提供'}")
        lines.append(f"- 故障摘要：{diagnosis.get('incident_summary') or '未提供'}")
        lines.append("")

        lines.append("## 当前严重度与趋势")
        lines.append("")
        lines.append(f"- 当前严重度：`{severity.get('current_severity', diagnosis.get('current_severity', 'unknown'))}`")
        lines.append(
            f"- 15 分钟预测：`{severity.get('predicted_severity_15m', diagnosis.get('predicted_severity_15m', 'unknown'))}`"
        )
        lines.append(
            f"- 30 分钟预测：`{severity.get('predicted_severity_30m', diagnosis.get('predicted_severity_30m', 'unknown'))}`"
        )
        lines.append(f"- 影响面摘要：{severity.get('impact_summary', diagnosis.get('impact_summary', '暂无'))}")
        lines.append("")

        lines.append("## Top 根因候选")
        lines.append("")
        if hypotheses:
            for item in hypotheses:
                lines.append(
                    f"- `#{item.get('rank', '?')}` **{item.get('title', '未知候选')}** "
                    f"(confidence={item.get('confidence', 'n/a')}, type={item.get('candidate_type', 'unknown')})"
                )
                lines.append(f"  - 说明：{item.get('evidence_summary', '暂无说明')}")
        else:
            lines.append("- 暂无根因候选")
        lines.append("")

        lines.append("## 关键证据")
        lines.append("")
        if evidence:
            for item in evidence:
                lines.append(
                    f"- **{item.get('evidence_type', 'unknown')}**: {item.get('summary', '暂无摘要')} "
                    f"(weight={item.get('weight', 'n/a')}, direction={item.get('direction', 'support')})"
                )
        else:
            lines.append("- 暂无证据")
        lines.append("")

        lines.append("## 建议动作")
        lines.append("")
        top = hypotheses[0] if hypotheses else {}
        top_type = top.get("candidate_type", "")
        if top_type == "deployment_or_config_change":
            lines.append("- 立即核对最近 30 分钟的部署、灰度、配置变更和回滚点。")
            lines.append("- 如有明显可疑变更，优先准备快速回滚。")
        elif top_type == "dependency_resource_failure":
            lines.append("- 优先检查 Redis / RDS / SLB / Gateway 等共享依赖资源的健康状况。")
            lines.append("- 核对连接池、慢查询、超时和网络抖动。")
        elif top_type == "service_discovery_or_network":
            lines.append("- 检查 DNS、CoreDNS、SLB 健康检查、VPC 路由和跨可用区网络路径。")
            lines.append("- 对关键依赖执行定点探测，确认解析结果和网络抖动是否一致。")
        elif top_type == "permission_or_credentials_regression":
            lines.append("- 核对最近的 RAM policy、STS role、访问密钥轮转和授权边界。")
            lines.append("- 对失败请求抽样，确认 AccessDenied 或签名校验错误是否集中出现。")
        elif top_type == "capacity_or_traffic_exhaustion":
            lines.append("- 优先检查连接数、线程池、CPU、内存和数据库容量上限。")
            lines.append("- 必要时先限流或扩容，再确认是否存在异常流量或慢请求堆积。")
        elif top_type == "async_backlog_or_backpressure":
            lines.append("- 核对 RocketMQ / 队列 backlog、消费组堆积和失败重试。")
            lines.append("- 优先保护同步主链路，避免异步积压继续向入口放大。")
        else:
            lines.append("- 检查应用侧重试、熔断、限流策略是否放大了局部异常。")
            lines.append("- 优先确认是否需要对入口流量做降级或限流。")
        lines.append("")

        lines.append("## 不确定性说明")
        lines.append("")
        lines.append("- 当前报告优先基于文本 dossier / 项目材料生成；如要提高精度，后续再叠加 CloudMonitor / ARMS / SLS / ActionTrail 结构化证据。")
        lines.append("- 结论属于候选排序结果，不应替代人工值班工程师的最终判断。")
        lines.append("")

        return "\n".join(lines)
