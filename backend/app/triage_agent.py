from __future__ import annotations

import json
from typing import Any, Dict

from .schemas import TriageRequest, TriageResponse, TriageResult


FRAMEWORK_NAME = "Microsoft Agent Framework + DeepSeek"
AGENT_NAME = "TriageAgent"


def build_triage_prompt(payload: TriageRequest) -> str:
    return (
        "你是医疗分诊智能体。请根据患者输入做分诊结构化提取。\n"
        "必须只返回 JSON，不要返回 markdown，不要解释。\n"
        "JSON schema:\n"
        "{\n"
        '  "chief_complaint": "string",\n'
        '  "symptoms": [{"name":"string","duration":"string|null","severity":"string|null"}],\n'
        '  "risk_level": "low|medium|high|emergency",\n'
        '  "recommended_department": "string|null",\n'
        '  "missing_information": ["string"],\n'
        '  "triage_notes": "string"\n'
        "}\n\n"
        f"语言: {payload.language}\n"
        f"case_id: {payload.case_id}\n"
        f"患者输入: {payload.patient_input}\n"
    )


def extract_triage_json(raw_text: str) -> Dict[str, Any]:
    text = raw_text.strip()
    if not text:
        raise ValueError("Empty triage output from agent.")

    # 兼容模型偶发的前后缀文本，只截取最外层 JSON 对象解析。
    start = text.find("{")
    end = text.rfind("}")
    segment = text[start : end + 1] if start >= 0 and end > start else text
    obj = json.loads(segment)
    if not isinstance(obj, dict):
        raise ValueError("Agent output is not a JSON object.")
    return obj


def build_mock_triage_response(payload: TriageRequest) -> TriageResponse:
    # Fallback used only when user wants local development without cloud runtime.
    text = payload.patient_input.strip()
    chief = text[:40] + ("..." if len(text) > 40 else "")
    return TriageResponse(
        framework=f"{FRAMEWORK_NAME} (mock)",
        agent_name=AGENT_NAME,
        result=TriageResult(
            chief_complaint=chief or "未提供主诉",
            symptoms=[],
            risk_level="medium",
            recommended_department="General Medicine",
            missing_information=["体温", "基础病史", "过敏史"],
            triage_notes="Mock response for local dev. Enable DeepSeek runtime to get real output.",
        ),
    )
