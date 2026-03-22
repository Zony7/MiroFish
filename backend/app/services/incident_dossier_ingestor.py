"""
故障 dossier 样例和项目文本接入器
优先消费 Markdown / 文本材料，而不是直接依赖云平台 API。
"""

from __future__ import annotations

import os
from typing import Any, Dict, List, Optional

from ..models.project import Project
from .incident_text_parser import IncidentTextParser


class IncidentDossierIngestor:
    """管理样例 dossier 和项目文本材料"""

    SAMPLE_ROOT = os.path.abspath(
        os.path.join(os.path.dirname(__file__), "../../sample_data/mimoroot_dossiers")
    )

    def __init__(self) -> None:
        self.parser = IncidentTextParser()

    def list_sample_dossiers(self) -> List[Dict[str, Any]]:
        """列出本地样例 dossier"""
        if not os.path.exists(self.SAMPLE_ROOT):
            return []

        items: List[Dict[str, Any]] = []
        for filename in sorted(os.listdir(self.SAMPLE_ROOT)):
            if not filename.endswith(".md"):
                continue

            dossier_name = filename[:-3]
            dossier = self.load_sample_dossier(dossier_name)
            context = dossier.get("context", {})
            items.append(
                {
                    "dossier_name": dossier_name,
                    "title": context.get("incident_title", dossier_name),
                    "summary": context.get("incident_summary", ""),
                    "severity_hint": context.get("severity_hint", "unknown"),
                    "services": context.get("services", []),
                }
            )
        return items

    def parse_markdown(self, markdown: str, dossier_name: str = "inline_dossier", source_type: str = "inline_dossier") -> Dict[str, Any]:
        """解析任意 Markdown dossier 文本"""
        cleaned = (markdown or "").strip()
        if not cleaned:
            raise ValueError("dossier_markdown 不能为空")

        parsed = self.parser.parse_text(cleaned)
        evidence = self.parser.extract_evidence(parsed)
        return {
            "dossier_name": dossier_name,
            "source_type": source_type,
            "markdown": cleaned,
            "parsed": parsed,
            "context": parsed.get("context", {}),
            "evidence": evidence,
            "data_sources": ["incident_dossier"],
        }

    def load_sample_dossier(self, dossier_name: str) -> Dict[str, Any]:
        """读取单个样例 dossier"""
        filename = dossier_name if dossier_name.endswith(".md") else f"{dossier_name}.md"
        path = os.path.join(self.SAMPLE_ROOT, filename)
        if not os.path.exists(path):
            raise ValueError(f"样例 dossier 不存在: {dossier_name}")

        with open(path, "r", encoding="utf-8") as f:
            markdown = f.read()

        payload = self.parse_markdown(
            markdown=markdown,
            dossier_name=dossier_name.replace(".md", ""),
            source_type="sample_dossier",
        )
        payload["path"] = path
        return payload

    def build_project_dossier(self, project: Project, extracted_text: Optional[str]) -> Optional[Dict[str, Any]]:
        """将项目材料聚合为 dossier 风格上下文"""
        if not extracted_text or not extracted_text.strip():
            return None

        markdown = self._materialize_project_markdown(project, extracted_text)
        payload = self.parse_markdown(
            markdown=markdown,
            dossier_name=project.project_id,
            source_type="project_text",
        )
        payload["data_sources"] = ["project_files", "incident_dossier"]
        return payload

    def _materialize_project_markdown(self, project: Project, extracted_text: str) -> str:
        file_names = ", ".join(item.get("filename", "") for item in project.files[:8] if item.get("filename")) or "未命名材料"
        title = project.name or "项目故障材料"
        summary_lines = [
            "## 事件摘要",
            extracted_text.strip(),
            "",
            "## 诊断目标",
            "请基于上述材料判断严重度、根因候选和未来 30 分钟影响扩散趋势。",
            "",
            "## 材料来源",
            f"- 项目 ID: `{project.project_id}`",
            f"- 文件列表: {file_names}",
        ]
        return f"# {title}\n\n" + "\n".join(summary_lines)
