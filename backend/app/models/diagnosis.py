"""
诊断状态模型
用于承载 MimoRoot 的 diagnosis 主线
"""

import json
import os
import uuid
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any, Dict, List, Optional

from ..config import Config


class DiagnosisStatus(str, Enum):
    """诊断状态"""
    CREATED = "created"
    PREPARING = "preparing"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"


class DiagnosisStage(str, Enum):
    """诊断阶段"""
    CREATED = "created"
    PREPARING_CONTEXT = "preparing_context"
    ANALYZING_EVIDENCE = "analyzing_evidence"
    RANKING_ROOT_CAUSES = "ranking_root_causes"
    PREDICTING_IMPACT = "predicting_impact"
    REPORT_READY = "report_ready"


@dataclass
class Diagnosis:
    """诊断对象"""

    diagnosis_id: str
    project_id: str
    graph_id: str
    incident_title: str
    incident_summary: str
    diagnosis_goal: str
    sample_bundle: Optional[str] = None
    sample_dossier: Optional[str] = None
    context_mode: str = "project_text"
    status: DiagnosisStatus = DiagnosisStatus.CREATED
    stage: DiagnosisStage = DiagnosisStage.CREATED
    task_id: Optional[str] = None
    data_sources: List[str] = field(default_factory=list)
    evidence_count: int = 0
    hypothesis_count: int = 0
    current_severity: str = "unknown"
    predicted_severity_15m: str = "unknown"
    predicted_severity_30m: str = "unknown"
    impact_summary: str = ""
    top_root_causes: List[Dict[str, Any]] = field(default_factory=list)
    created_at: str = field(default_factory=lambda: datetime.now().isoformat())
    updated_at: str = field(default_factory=lambda: datetime.now().isoformat())
    error: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        return {
            "diagnosis_id": self.diagnosis_id,
            "project_id": self.project_id,
            "graph_id": self.graph_id,
            "incident_title": self.incident_title,
            "incident_summary": self.incident_summary,
            "diagnosis_goal": self.diagnosis_goal,
            "sample_bundle": self.sample_bundle,
            "sample_dossier": self.sample_dossier,
            "context_mode": self.context_mode,
            "status": self.status.value if isinstance(self.status, DiagnosisStatus) else self.status,
            "stage": self.stage.value if isinstance(self.stage, DiagnosisStage) else self.stage,
            "task_id": self.task_id,
            "data_sources": self.data_sources,
            "evidence_count": self.evidence_count,
            "hypothesis_count": self.hypothesis_count,
            "current_severity": self.current_severity,
            "predicted_severity_15m": self.predicted_severity_15m,
            "predicted_severity_30m": self.predicted_severity_30m,
            "impact_summary": self.impact_summary,
            "top_root_causes": self.top_root_causes,
            "created_at": self.created_at,
            "updated_at": self.updated_at,
            "error": self.error,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Diagnosis":
        status = data.get("status", DiagnosisStatus.CREATED.value)
        stage = data.get("stage", DiagnosisStage.CREATED.value)
        if isinstance(status, str):
            status = DiagnosisStatus(status)
        if isinstance(stage, str):
            stage = DiagnosisStage(stage)

        return cls(
            diagnosis_id=data["diagnosis_id"],
            project_id=data.get("project_id", ""),
            graph_id=data.get("graph_id", ""),
            incident_title=data.get("incident_title", ""),
            incident_summary=data.get("incident_summary", ""),
            diagnosis_goal=data.get("diagnosis_goal", ""),
            sample_bundle=data.get("sample_bundle"),
            sample_dossier=data.get("sample_dossier"),
            context_mode=data.get("context_mode", "project_text"),
            status=status,
            stage=stage,
            task_id=data.get("task_id"),
            data_sources=data.get("data_sources", []),
            evidence_count=data.get("evidence_count", 0),
            hypothesis_count=data.get("hypothesis_count", 0),
            current_severity=data.get("current_severity", "unknown"),
            predicted_severity_15m=data.get("predicted_severity_15m", "unknown"),
            predicted_severity_30m=data.get("predicted_severity_30m", "unknown"),
            impact_summary=data.get("impact_summary", ""),
            top_root_causes=data.get("top_root_causes", []),
            created_at=data.get("created_at", datetime.now().isoformat()),
            updated_at=data.get("updated_at", datetime.now().isoformat()),
            error=data.get("error"),
        )


class DiagnosisManager:
    """诊断管理器 - 使用文件系统持久化诊断状态和工件"""

    DIAGNOSES_DIR = os.path.join(Config.UPLOAD_FOLDER, "diagnoses")

    @classmethod
    def _ensure_dir(cls) -> None:
        os.makedirs(cls.DIAGNOSES_DIR, exist_ok=True)

    @classmethod
    def _get_diagnosis_dir(cls, diagnosis_id: str) -> str:
        return os.path.join(cls.DIAGNOSES_DIR, diagnosis_id)

    @classmethod
    def _get_state_path(cls, diagnosis_id: str) -> str:
        return os.path.join(cls._get_diagnosis_dir(diagnosis_id), "state.json")

    @classmethod
    def _get_artifact_path(cls, diagnosis_id: str, artifact_name: str) -> str:
        return os.path.join(cls._get_diagnosis_dir(diagnosis_id), artifact_name)

    @classmethod
    def create_diagnosis(
        cls,
        project_id: str,
        graph_id: str,
        incident_title: str,
        incident_summary: str,
        diagnosis_goal: str,
        sample_bundle: Optional[str] = None,
        sample_dossier: Optional[str] = None,
        context_mode: str = "project_text",
        data_sources: Optional[List[str]] = None,
    ) -> Diagnosis:
        cls._ensure_dir()

        diagnosis_id = f"diag_{uuid.uuid4().hex[:12]}"
        diagnosis = Diagnosis(
            diagnosis_id=diagnosis_id,
            project_id=project_id,
            graph_id=graph_id,
            incident_title=incident_title or "Unnamed Incident",
            incident_summary=incident_summary or "",
            diagnosis_goal=diagnosis_goal or "",
            sample_bundle=sample_bundle,
            sample_dossier=sample_dossier,
            context_mode=context_mode,
            data_sources=data_sources or [],
        )
        os.makedirs(cls._get_diagnosis_dir(diagnosis_id), exist_ok=True)
        cls.save_diagnosis(diagnosis)
        return diagnosis

    @classmethod
    def save_diagnosis(cls, diagnosis: Diagnosis) -> None:
        cls._ensure_dir()
        os.makedirs(cls._get_diagnosis_dir(diagnosis.diagnosis_id), exist_ok=True)
        diagnosis.updated_at = datetime.now().isoformat()
        with open(cls._get_state_path(diagnosis.diagnosis_id), "w", encoding="utf-8") as f:
            json.dump(diagnosis.to_dict(), f, ensure_ascii=False, indent=2)

    @classmethod
    def get_diagnosis(cls, diagnosis_id: str) -> Optional[Diagnosis]:
        path = cls._get_state_path(diagnosis_id)
        if not os.path.exists(path):
            return None

        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
        return Diagnosis.from_dict(data)

    @classmethod
    def list_diagnoses(cls, limit: int = 50) -> List[Diagnosis]:
        cls._ensure_dir()
        items: List[Diagnosis] = []
        for diagnosis_id in os.listdir(cls.DIAGNOSES_DIR):
            diagnosis = cls.get_diagnosis(diagnosis_id)
            if diagnosis:
                items.append(diagnosis)
        items.sort(key=lambda d: d.created_at, reverse=True)
        return items[:limit]

    @classmethod
    def save_artifact(cls, diagnosis_id: str, artifact_name: str, data: Any) -> str:
        os.makedirs(cls._get_diagnosis_dir(diagnosis_id), exist_ok=True)
        path = cls._get_artifact_path(diagnosis_id, artifact_name)
        with open(path, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        return path

    @classmethod
    def get_artifact(cls, diagnosis_id: str, artifact_name: str) -> Optional[Any]:
        path = cls._get_artifact_path(diagnosis_id, artifact_name)
        if not os.path.exists(path):
            return None
        with open(path, "r", encoding="utf-8") as f:
            content = f.read()

        if artifact_name.endswith(".md") or artifact_name.endswith(".txt"):
            return {
                "content": content,
                "content_type": "text/markdown" if artifact_name.endswith(".md") else "text/plain",
            }

        try:
            return json.loads(content)
        except json.JSONDecodeError:
            return {
                "content": content,
                "content_type": "text/plain",
            }
