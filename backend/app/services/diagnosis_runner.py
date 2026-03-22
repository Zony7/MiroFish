"""
MimoRoot 诊断执行器
当前实现优先消费故障文本材料和 incident dossier，再结合结构化事件做轻量 RCA。
"""

import threading
from typing import Any, Dict, List, Optional

from ..models.diagnosis import DiagnosisManager, DiagnosisStage, DiagnosisStatus
from ..models.project import ProjectManager
from ..models.task import TaskManager, TaskStatus
from ..utils.logger import get_logger
from .aliyun_ingestors import AliyunIngestor
from .diagnosis_agents import get_default_diagnosis_agents
from .evidence_extractor import EvidenceExtractor
from .incident_dossier_ingestor import IncidentDossierIngestor
from .root_cause_ranker import RootCauseRanker

logger = get_logger("mirofish.diagnosis")


class DiagnosisRunner:
    """诊断执行器"""

    def __init__(self):
        self.task_manager = TaskManager()
        self.aliyun_ingestor = AliyunIngestor()
        self.dossier_ingestor = IncidentDossierIngestor()
        self.evidence_extractor = EvidenceExtractor()
        self.ranker = RootCauseRanker()

    def start_async(self, diagnosis_id: str) -> str:
        """异步启动诊断流程，返回 task_id"""
        diagnosis = DiagnosisManager.get_diagnosis(diagnosis_id)
        if not diagnosis:
            raise ValueError(f"诊断不存在: {diagnosis_id}")

        task_id = self.task_manager.create_task(
            task_type="diagnosis_run",
            metadata={"diagnosis_id": diagnosis_id, "graph_id": diagnosis.graph_id},
        )

        diagnosis.task_id = task_id
        diagnosis.status = DiagnosisStatus.PREPARING
        diagnosis.stage = DiagnosisStage.PREPARING_CONTEXT
        DiagnosisManager.save_diagnosis(diagnosis)

        thread = threading.Thread(target=self._run_worker, args=(diagnosis_id, task_id), daemon=True)
        thread.start()
        return task_id

    def _run_worker(self, diagnosis_id: str, task_id: str) -> None:
        diagnosis = DiagnosisManager.get_diagnosis(diagnosis_id)
        if not diagnosis:
            self.task_manager.fail_task(task_id, f"诊断不存在: {diagnosis_id}")
            return

        try:
            project = ProjectManager.get_project(diagnosis.project_id)

            self.task_manager.update_task(
                task_id,
                status=TaskStatus.PROCESSING,
                progress=5,
                message="准备故障上下文...",
            )

            diagnosis.status = DiagnosisStatus.RUNNING
            diagnosis.stage = DiagnosisStage.PREPARING_CONTEXT
            DiagnosisManager.save_diagnosis(diagnosis)

            normalized_bundle: Optional[Dict[str, Any]] = None
            if diagnosis.sample_bundle:
                raw_bundle = self.aliyun_ingestor.load_sample_bundle(diagnosis.sample_bundle)
                normalized_bundle = self.aliyun_ingestor.normalize_bundle(raw_bundle)
                DiagnosisManager.save_artifact(diagnosis_id, "raw_bundle.json", raw_bundle)
                DiagnosisManager.save_artifact(diagnosis_id, "normalized_bundle.json", normalized_bundle)

                incident_context = normalized_bundle.get("incident_context", {})
                if incident_context:
                    if not diagnosis.incident_title:
                        diagnosis.incident_title = incident_context.get("title", diagnosis.incident_title)
                    if not diagnosis.incident_summary:
                        diagnosis.incident_summary = incident_context.get("summary", diagnosis.incident_summary)
                    if not diagnosis.diagnosis_goal:
                        diagnosis.diagnosis_goal = incident_context.get("diagnosis_goal", diagnosis.diagnosis_goal)
                    diagnosis.data_sources = normalized_bundle.get("data_sources", diagnosis.data_sources)
                    DiagnosisManager.save_diagnosis(diagnosis)

            dossier_payload = self._load_textual_context(diagnosis, project)
            if dossier_payload:
                context = dossier_payload.get("context", {})
                if context:
                    diagnosis.incident_title = context.get("incident_title", diagnosis.incident_title) or diagnosis.incident_title
                    diagnosis.incident_summary = context.get("incident_summary", diagnosis.incident_summary) or diagnosis.incident_summary
                    diagnosis.diagnosis_goal = context.get("diagnosis_goal", diagnosis.diagnosis_goal) or diagnosis.diagnosis_goal
                diagnosis.data_sources = self._merge_data_sources(diagnosis.data_sources, dossier_payload.get("data_sources", []))
                DiagnosisManager.save_artifact(
                    diagnosis_id,
                    "incident_dossier.json",
                    {
                        "source_type": dossier_payload.get("source_type"),
                        "dossier_name": dossier_payload.get("dossier_name"),
                        "context": dossier_payload.get("context", {}),
                        "parsed": dossier_payload.get("parsed", {}),
                        "markdown": dossier_payload.get("markdown", ""),
                    },
                )
                DiagnosisManager.save_diagnosis(diagnosis)

            evidence = self._build_initial_evidence(diagnosis, project, normalized_bundle, dossier_payload)
            DiagnosisManager.save_artifact(diagnosis_id, "evidence.json", {"items": evidence})
            diagnosis.evidence_count = len(evidence)
            DiagnosisManager.save_diagnosis(diagnosis)

            analysis_plan = {
                "agents": [agent.to_dict() for agent in get_default_diagnosis_agents()],
                "graph_id": diagnosis.graph_id,
                "project_id": diagnosis.project_id,
                "incident_title": diagnosis.incident_title,
            }
            DiagnosisManager.save_artifact(diagnosis_id, "analysis_plan.json", analysis_plan)

            self.task_manager.update_task(
                task_id,
                progress=35,
                message="分析指标、日志、链路和变更证据...",
            )
            diagnosis.stage = DiagnosisStage.ANALYZING_EVIDENCE
            DiagnosisManager.save_diagnosis(diagnosis)

            hypotheses = self.ranker.rank(diagnosis.incident_summary, evidence)
            DiagnosisManager.save_artifact(diagnosis_id, "hypotheses.json", {"items": hypotheses})
            diagnosis.top_root_causes = hypotheses
            diagnosis.hypothesis_count = len(hypotheses)

            self.task_manager.update_task(
                task_id,
                progress=70,
                message="排序根因候选并预测严重度...",
            )
            diagnosis.stage = DiagnosisStage.RANKING_ROOT_CAUSES
            DiagnosisManager.save_diagnosis(diagnosis)

            severity = self._estimate_severity(diagnosis, evidence, dossier_payload)
            diagnosis.current_severity = severity["current_severity"]
            diagnosis.predicted_severity_15m = severity["predicted_severity_15m"]
            diagnosis.predicted_severity_30m = severity["predicted_severity_30m"]

            impact_summary = self._estimate_impact_summary(diagnosis, dossier_payload)
            diagnosis.impact_summary = impact_summary
            diagnosis.stage = DiagnosisStage.PREDICTING_IMPACT
            DiagnosisManager.save_diagnosis(diagnosis)
            DiagnosisManager.save_artifact(
                diagnosis_id,
                "severity.json",
                {
                    **severity,
                    "impact_summary": impact_summary,
                },
            )

            diagnosis.status = DiagnosisStatus.COMPLETED
            diagnosis.stage = DiagnosisStage.REPORT_READY
            DiagnosisManager.save_diagnosis(diagnosis)

            self.task_manager.complete_task(
                task_id,
                {
                    "diagnosis_id": diagnosis_id,
                    "status": diagnosis.status.value,
                    "stage": diagnosis.stage.value,
                    "hypothesis_count": diagnosis.hypothesis_count,
                },
            )
            logger.info(f"诊断骨架执行完成: {diagnosis_id}")
        except Exception as e:
            logger.error(f"诊断执行失败: {diagnosis_id}, error={str(e)}")
            diagnosis = DiagnosisManager.get_diagnosis(diagnosis_id)
            if diagnosis:
                diagnosis.status = DiagnosisStatus.FAILED
                diagnosis.error = str(e)
                DiagnosisManager.save_diagnosis(diagnosis)
            self.task_manager.fail_task(task_id, str(e))

    def _load_textual_context(self, diagnosis, project) -> Optional[Dict[str, Any]]:
        """优先加载 incident dossier 或项目文本材料"""
        if diagnosis.context_mode == "inline_dossier":
            inline_source = DiagnosisManager.get_artifact(diagnosis.diagnosis_id, "source_dossier.json")
            if inline_source:
                return inline_source

        if diagnosis.sample_dossier:
            return self.dossier_ingestor.load_sample_dossier(diagnosis.sample_dossier)

        if project:
            extracted_text = ProjectManager.get_extracted_text(project.project_id)
            return self.dossier_ingestor.build_project_dossier(project, extracted_text)

        return None

    def _build_initial_evidence(
        self,
        diagnosis,
        project,
        normalized_bundle: Optional[Dict[str, Any]] = None,
        dossier_payload: Optional[Dict[str, Any]] = None,
    ) -> List[Dict[str, object]]:
        """构造证据集，优先使用文本 dossier，其次叠加结构化样例数据"""
        items: List[Dict[str, object]] = []

        if dossier_payload:
            items.extend(dossier_payload.get("evidence", []))
        elif diagnosis.incident_summary:
            items.append(
                {
                    "evidence_type": "incident_summary",
                    "summary": diagnosis.incident_summary,
                    "weight": 0.45,
                    "direction": "support",
                }
            )

        if normalized_bundle:
            items.extend(
                self.evidence_extractor.extract(
                    normalized_bundle=normalized_bundle,
                    incident_summary=diagnosis.incident_summary,
                )
            )

        if diagnosis.graph_id:
            items.append(
                {
                    "evidence_type": "graph_context",
                    "summary": f"图谱上下文已准备，可用于 incident-centered subgraph 检索: {diagnosis.graph_id}",
                    "weight": 0.35,
                    "direction": "support",
                }
            )

        if project and project.files:
            items.append(
                {
                    "evidence_type": "historical_documents",
                    "summary": f"项目中已上传 {len(project.files)} 份材料，可用于历史案例召回与故障先验构建。",
                    "weight": 0.25,
                    "direction": "support",
                }
            )

        # 去重：同类 summary 完全相同的 evidence 仅保留一份
        deduped: List[Dict[str, object]] = []
        seen = set()
        for item in items:
            key = (item.get("evidence_type"), item.get("summary"))
            if key in seen:
                continue
            seen.add(key)
            deduped.append(item)

        return deduped

    def _estimate_severity(
        self,
        diagnosis,
        evidence: List[Dict[str, object]],
        dossier_payload: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, str]:
        """根据文本信号和结构化证据估计严重度"""
        context = dossier_payload.get("context", {}) if dossier_payload else {}
        severity_hint = context.get("severity_hint", "")
        text = "\n".join(
            [
                diagnosis.incident_title or "",
                diagnosis.incident_summary or "",
                context.get("impact_summary", ""),
                " ".join(str(item.get("summary", "")) for item in evidence[:20]),
            ]
        ).lower()

        if severity_hint == "P1" or any(keyword in text for keyword in ["不可用", "全站", "核心链路", "5xx", "支付失败", "大面积"]):
            current = "P1"
        elif severity_hint == "P2" or any(keyword in text for keyword in ["超时", "延迟", "积压", "抖动", "失败率升高"]):
            current = "P2"
        else:
            current = "P3"

        high_risk_signals = sum(
            1
            for item in evidence
            if item.get("evidence_type") in {"change_window", "network_signal", "permission_signal", "queue_backlog"}
        )

        if current == "P1":
            next_15 = "P1"
            next_30 = "P1"
        elif current == "P2" and high_risk_signals >= 2:
            next_15 = "P2"
            next_30 = "P1"
        elif current == "P2":
            next_15 = "P2"
            next_30 = "P2"
        else:
            next_15 = "P3"
            next_30 = "P2"

        return {
            "current_severity": current,
            "predicted_severity_15m": next_15,
            "predicted_severity_30m": next_30,
        }

    def _estimate_impact_summary(self, diagnosis, dossier_payload: Optional[Dict[str, Any]] = None) -> str:
        """根据 dossier 和严重度生成影响面描述"""
        context = dossier_payload.get("context", {}) if dossier_payload else {}
        services = context.get("services", [])
        if context.get("impact_summary"):
            base = context["impact_summary"]
            if services:
                return f"{base} 重点关注服务/资源: {', '.join(services[:6])}。"
            return base

        if diagnosis.current_severity == "P1":
            return "当前故障疑似已进入核心业务路径，建议优先评估入口流量、核心交易链路和共享依赖资源的 blast radius。"
        if diagnosis.current_severity == "P2":
            return "当前故障可能会在 30 分钟内向上下游服务扩散，建议优先检查重试放大、连接池耗尽和共享中间件资源。"
        return "当前故障影响面可能仍可控，建议先聚焦最近变更窗口和单点依赖，再决定是否升级处置等级。"

    def _merge_data_sources(self, current: List[str], extra: List[str]) -> List[str]:
        merged: List[str] = []
        for item in list(current or []) + list(extra or []):
            if item and item not in merged:
                merged.append(item)
        return merged
