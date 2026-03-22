"""
MimoRoot Diagnosis API
第一版提供 diagnosis 主线骨架接口
"""

import os
import tempfile
import traceback
from flask import jsonify, request

from . import diagnosis_bp
from ..models.diagnosis import DiagnosisManager
from ..models.project import ProjectManager
from ..models.task import TaskManager
from ..services.aliyun_ingestors import AliyunIngestor
from ..services.diagnosis_report_builder import DiagnosisReportBuilder
from ..services.diagnosis_runner import DiagnosisRunner
from ..services.incident_dossier_ingestor import IncidentDossierIngestor
from ..services.text_processor import TextProcessor
from ..utils.file_parser import FileParser
from ..utils.logger import get_logger

logger = get_logger("mirofish.api.diagnosis")
ingestor = AliyunIngestor()
dossier_ingestor = IncidentDossierIngestor()


@diagnosis_bp.route("/create", methods=["POST"])
def create_diagnosis():
    """创建诊断任务上下文"""
    try:
        data = request.get_json() or {}
        project_id = data.get("project_id")
        project_name = data.get("project_name", "MimoRoot Diagnosis Sandbox")
        project = None
        if project_id:
            project = ProjectManager.get_project(project_id)
            if not project:
                return jsonify({"success": False, "error": f"项目不存在: {project_id}"}), 404

        graph_id = data.get("graph_id") or (project.graph_id if project else "") or ""

        sample_bundle = data.get("sample_bundle")
        sample_dossier = data.get("sample_dossier")
        dossier_markdown = data.get("dossier_markdown", "")
        incident_title = data.get("incident_title", "Unnamed Incident")
        incident_summary = data.get("incident_summary", "")
        diagnosis_goal = data.get("diagnosis_goal", "")
        context_mode = "project_text"

        if sample_bundle:
            bundle = ingestor.load_sample_bundle(sample_bundle)
            incident_context = bundle.get("incident_context", {})
            incident_title = incident_context.get("title", incident_title)
            incident_summary = incident_context.get("summary", incident_summary)
            diagnosis_goal = incident_context.get("diagnosis_goal", diagnosis_goal)
            context_mode = "sample_bundle"

        if sample_dossier:
            dossier = dossier_ingestor.load_sample_dossier(sample_dossier)
            context = dossier.get("context", {})
            incident_title = context.get("incident_title", incident_title)
            incident_summary = context.get("incident_summary", incident_summary)
            diagnosis_goal = context.get("diagnosis_goal", diagnosis_goal)
            context_mode = "sample_dossier"

        inline_dossier = None
        if dossier_markdown and dossier_markdown.strip():
            inline_dossier = dossier_ingestor.parse_markdown(
                markdown=dossier_markdown,
                dossier_name="inline_dossier",
                source_type="inline_dossier",
            )
            context = inline_dossier.get("context", {})
            incident_title = context.get("incident_title", incident_title)
            incident_summary = context.get("incident_summary", incident_summary)
            diagnosis_goal = context.get("diagnosis_goal", diagnosis_goal)
            context_mode = "inline_dossier"

        if not project:
            inferred_name = incident_title or project_name
            project = ProjectManager.create_project(name=inferred_name or "MimoRoot Diagnosis Sandbox")
            project.simulation_requirement = diagnosis_goal or "面向阿里云故障的严重度判断、根因候选排序与影响扩散预测"
            project.scenario_type = "fault_diagnosis"
            ProjectManager.save_project(project)
            project_id = project.project_id

        diagnosis = DiagnosisManager.create_diagnosis(
            project_id=project_id,
            graph_id=graph_id,
            incident_title=incident_title,
            incident_summary=incident_summary,
            diagnosis_goal=diagnosis_goal,
            sample_bundle=sample_bundle,
            sample_dossier=sample_dossier,
            context_mode=context_mode,
            data_sources=data.get("data_sources", []),
        )

        if inline_dossier:
            DiagnosisManager.save_artifact(
                diagnosis.diagnosis_id,
                "source_dossier.json",
                {
                    "source_type": inline_dossier.get("source_type"),
                    "dossier_name": inline_dossier.get("dossier_name"),
                    "context": inline_dossier.get("context", {}),
                    "parsed": inline_dossier.get("parsed", {}),
                    "markdown": inline_dossier.get("markdown", ""),
                    "evidence": inline_dossier.get("evidence", []),
                    "data_sources": inline_dossier.get("data_sources", []),
                },
            )

        return jsonify({"success": True, "data": diagnosis.to_dict()})
    except Exception as e:
        logger.error(f"创建 diagnosis 失败: {str(e)}")
        return jsonify({"success": False, "error": str(e), "traceback": traceback.format_exc()}), 500


@diagnosis_bp.route("/<diagnosis_id>", methods=["GET"])
def get_diagnosis(diagnosis_id: str):
    """获取单个 diagnosis 状态"""
    diagnosis = DiagnosisManager.get_diagnosis(diagnosis_id)
    if not diagnosis:
        return jsonify({"success": False, "error": f"诊断不存在: {diagnosis_id}"}), 404
    return jsonify({"success": True, "data": diagnosis.to_dict()})


@diagnosis_bp.route("/list", methods=["GET"])
def list_diagnoses():
    """列出 diagnosis"""
    limit = request.args.get("limit", 50, type=int)
    diagnoses = DiagnosisManager.list_diagnoses(limit=limit)
    return jsonify(
        {
            "success": True,
            "count": len(diagnoses),
            "data": [item.to_dict() for item in diagnoses],
        }
    )


@diagnosis_bp.route("/start", methods=["POST"])
def start_diagnosis():
    """异步启动 diagnosis 执行"""
    try:
        data = request.get_json() or {}
        diagnosis_id = data.get("diagnosis_id")
        if not diagnosis_id:
            return jsonify({"success": False, "error": "请提供 diagnosis_id"}), 400

        diagnosis = DiagnosisManager.get_diagnosis(diagnosis_id)
        if not diagnosis:
            return jsonify({"success": False, "error": f"诊断不存在: {diagnosis_id}"}), 404

        runner = DiagnosisRunner()
        task_id = runner.start_async(diagnosis_id)
        diagnosis = DiagnosisManager.get_diagnosis(diagnosis_id)

        return jsonify(
            {
                "success": True,
                "data": {
                    "diagnosis": diagnosis.to_dict() if diagnosis else None,
                    "task_id": task_id,
                    "message": "诊断任务已启动",
                },
            }
        )
    except Exception as e:
        logger.error(f"启动 diagnosis 失败: {str(e)}")
        return jsonify({"success": False, "error": str(e), "traceback": traceback.format_exc()}), 500


@diagnosis_bp.route("/status/<diagnosis_id>", methods=["GET"])
def get_diagnosis_status(diagnosis_id: str):
    """获取 diagnosis 状态和关联 task 进度"""
    diagnosis = DiagnosisManager.get_diagnosis(diagnosis_id)
    if not diagnosis:
        return jsonify({"success": False, "error": f"诊断不存在: {diagnosis_id}"}), 404

    task = None
    if diagnosis.task_id:
        task = TaskManager().get_task(diagnosis.task_id)

    return jsonify(
        {
            "success": True,
            "data": {
                "diagnosis": diagnosis.to_dict(),
                "task": task.to_dict() if task else None,
            },
        }
    )


@diagnosis_bp.route("/artifacts/<diagnosis_id>/<artifact_name>", methods=["GET"])
def get_diagnosis_artifact(diagnosis_id: str, artifact_name: str):
    """读取 diagnosis 工件文件"""
    diagnosis = DiagnosisManager.get_diagnosis(diagnosis_id)
    if not diagnosis:
        return jsonify({"success": False, "error": f"诊断不存在: {diagnosis_id}"}), 404

    artifact = DiagnosisManager.get_artifact(diagnosis_id, artifact_name)
    if artifact is None:
        return jsonify({"success": False, "error": f"工件不存在: {artifact_name}"}), 404

    return jsonify({"success": True, "data": artifact})


@diagnosis_bp.route("/report", methods=["POST"])
def build_diagnosis_report():
    """根据 diagnosis 工件生成诊断报告"""
    try:
        data = request.get_json() or {}
        diagnosis_id = data.get("diagnosis_id")
        if not diagnosis_id:
            return jsonify({"success": False, "error": "请提供 diagnosis_id"}), 400

        diagnosis = DiagnosisManager.get_diagnosis(diagnosis_id)
        if not diagnosis:
            return jsonify({"success": False, "error": f"诊断不存在: {diagnosis_id}"}), 404

        builder = DiagnosisReportBuilder()
        result = builder.build(diagnosis_id)
        return jsonify({"success": True, "data": result})
    except Exception as e:
        logger.error(f"生成 diagnosis 报告失败: {str(e)}")
        return jsonify({"success": False, "error": str(e), "traceback": traceback.format_exc()}), 500


@diagnosis_bp.route("/sample-bundles", methods=["GET"])
def list_sample_bundles():
    """列出本地已准备好的阿里云样例数据包"""
    return jsonify({"success": True, "data": ingestor.list_sample_bundles()})


@diagnosis_bp.route("/dossier-samples", methods=["GET"])
def list_dossier_samples():
    """列出本地已准备好的 incident dossier 样例"""
    return jsonify({"success": True, "data": dossier_ingestor.list_sample_dossiers()})


@diagnosis_bp.route("/dossier-samples/<dossier_name>", methods=["GET"])
def get_dossier_sample(dossier_name: str):
    """获取单个 incident dossier 样例详情"""
    try:
        dossier = dossier_ingestor.load_sample_dossier(dossier_name)
        return jsonify({"success": True, "data": dossier})
    except Exception as e:
        logger.error(f"读取 dossier 样例失败: {str(e)}")
        return jsonify({"success": False, "error": str(e)}), 404


@diagnosis_bp.route("/dossier/parse", methods=["POST"])
def parse_inline_dossier():
    """解析任意粘贴的 Markdown dossier，并返回预览结构"""
    try:
        data = request.get_json() or {}
        markdown = data.get("dossier_markdown", "")
        dossier_name = data.get("dossier_name", "inline_dossier")
        payload = dossier_ingestor.parse_markdown(markdown=markdown, dossier_name=dossier_name)
        return jsonify({"success": True, "data": payload})
    except Exception as e:
        logger.error(f"解析 inline dossier 失败: {str(e)}")
        return jsonify({"success": False, "error": str(e), "traceback": traceback.format_exc()}), 400


@diagnosis_bp.route("/dossier/parse-file", methods=["POST"])
def parse_uploaded_dossier():
    """解析上传的 dossier 文件，支持 md/txt/pdf"""
    temp_path = None
    try:
        uploaded_file = request.files.get("file")
        if not uploaded_file or not uploaded_file.filename:
            return jsonify({"success": False, "error": "请上传 file"}), 400

        suffix = os.path.splitext(uploaded_file.filename)[1].lower()
        if suffix not in FileParser.SUPPORTED_EXTENSIONS:
            allowed = ", ".join(sorted(FileParser.SUPPORTED_EXTENSIONS))
            return jsonify({"success": False, "error": f"不支持的文件格式: {suffix}，支持 {allowed}"}), 400

        with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tmp:
            temp_path = tmp.name
        uploaded_file.save(temp_path)

        extracted_text = FileParser.extract_text(temp_path)
        markdown = TextProcessor.preprocess_text(extracted_text)
        payload = dossier_ingestor.parse_markdown(
            markdown=markdown,
            dossier_name=os.path.splitext(uploaded_file.filename)[0] or "uploaded_dossier",
            source_type="uploaded_file",
        )
        payload["original_filename"] = uploaded_file.filename
        return jsonify({"success": True, "data": payload})
    except Exception as e:
        logger.error(f"解析 dossier 文件失败: {str(e)}")
        return jsonify({"success": False, "error": str(e), "traceback": traceback.format_exc()}), 400
    finally:
        if temp_path and os.path.exists(temp_path):
            os.remove(temp_path)
