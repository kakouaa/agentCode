"""报告智能体提示词与输出解析模块。"""

from __future__ import annotations

import json
from typing import Any, Dict, Optional

from .schemas import (
    DiagnosisRunResponse,
    ReportRequest,
    ReportResponse,
    ReportResult,
    ReviewRunResponse,
    TriageRunResponse,
)


FRAMEWORK_NAME = "Microsoft Agent Framework + DeepSeek"
AGENT_NAME = "ReportAgent"


def build_report_prompt(
    payload: ReportRequest,
    triage_context: Optional[TriageRunResponse],
    diagnosis_context: Optional[DiagnosisRunResponse],
    review_context: Optional[ReviewRunResponse],
) -> str:
    """构建报告智能体输入提示词。"""
    triage_text = "无"
    if triage_context is not None:
        triage_text = (
            f"主诉:{triage_context.triage.result.chief_complaint}; "
            f"分诊风险:{triage_context.triage.result.risk_level}; "
            f"分诊备注:{triage_context.triage.result.triage_notes}"
        )

    diagnosis_text = "无"
    if diagnosis_context is not None:
        diagnosis_text = (
            f"初步诊断:{diagnosis_context.diagnosis.result.preliminary_diagnosis}; "
            f"风险等级:{diagnosis_context.diagnosis.result.risk_level}; "
            f"诊断建议:{diagnosis_context.diagnosis.result.medical_advice}"
        )

    review_text = "无"
    if review_context is not None:
        review_text = (
            f"审核风险:{review_context.review.result.risk_level}; "
            f"逻辑一致性:{review_context.review.result.logic_consistency}; "
            f"审核意见:{review_context.review.result.review_comments}; "
            f"修订建议:{review_context.review.result.revised_advice}"
        )

    return (
        "你是医疗报告智能体。请基于分诊、诊断、审核信息生成结构化报告。\n"
        "必须只返回 JSON，不要返回 markdown 代码块，不要解释。\n"
        "JSON schema:\n"
        "{\n"
        '  "summary": "string",\n'
        '  "key_findings": ["string"],\n'
        '  "risk_alerts": ["string"],\n'
        '  "recommended_plan": ["string"],\n'
        '  "follow_up": "string",\n'
        '  "markdown_report": "string",\n'
        '  "structured_record": {"key":"value"}\n'
        "}\n\n"
        f"语言: {payload.language}\n"
        f"case_id: {payload.case_id}\n"
        f"报告输入: {payload.report_input}\n"
        f"分诊上下文: {triage_text}\n"
        f"诊断上下文: {diagnosis_text}\n"
        f"审核上下文: {review_text}\n"
    )


def extract_report_json(raw_text: str) -> Dict[str, Any]:
    """从模型输出中提取 JSON 并转换为字典。"""
    text = raw_text.strip()
    if not text:
        raise ValueError("Empty report output from agent.")

    # 兼容模型偶发的前后缀文本，只截取最外层 JSON 对象解析。
    start = text.find("{")
    end = text.rfind("}")
    segment = text[start : end + 1] if start >= 0 and end > start else text
    obj = json.loads(segment)
    if not isinstance(obj, dict):
        raise ValueError("Agent output is not a JSON object.")
    return obj


def build_mock_report_response(payload: ReportRequest) -> ReportResponse:
    """构建本地联调的固定报告输出。"""
    text = payload.report_input[:40] + ("..." if len(payload.report_input) > 40 else "")
    markdown = (
        f"# 诊疗辅助报告\n\n"
        f"## 总结\n"
        f"基于当前多阶段结果形成阶段性报告（{text}）。\n\n"
        f"## 风险提示\n"
        f"- 需补充客观检查\n"
        f"- 关注症状变化\n\n"
        f"## 建议\n"
        f"- 尽快线下复诊\n"
        f"- 完善血常规/影像检查\n"
    )
    return ReportResponse(
        framework=f"{FRAMEWORK_NAME} (mock)",
        agent_name=AGENT_NAME,
        result=ReportResult(
            summary="已生成阶段性诊疗辅助报告。",
            key_findings=["症状与初步诊断基本一致", "审核指出证据链需加强"],
            risk_alerts=["存在信息不完整风险"],
            recommended_plan=["完善化验检查", "结合临床复评"],
            follow_up="建议24小时内复诊并补充检查结果。",
            markdown_report=markdown,
            structured_record={
                "report_stage": "draft",
                "source": "report_agent",
                "language": payload.language,
            },
        ),
    )
