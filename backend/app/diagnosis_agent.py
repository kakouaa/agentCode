from __future__ import annotations

import json
from typing import Any, Dict, Optional

from .schemas import (
    DiagnosisDisease,
    DiagnosisRequest,
    DiagnosisResponse,
    DiagnosisResult,
    TriageRunResponse,
)


FRAMEWORK_NAME = "Microsoft Agent Framework + DeepSeek"
AGENT_NAME = "DiagnosisAgent"


def build_diagnosis_prompt(
    payload: DiagnosisRequest,
    triage_context: Optional[TriageRunResponse],
) -> str:
    # 将最近分诊结果压缩为文本上下文，供诊断智能体参考。
    triage_text = "无"
    if triage_context is not None:
        triage_result = triage_context.triage.result
        triage_text = (
            f"主诉:{triage_result.chief_complaint}; "
            f"风险:{triage_result.risk_level}; "
            f"分诊建议科室:{triage_result.recommended_department}; "
            f"分诊备注:{triage_result.triage_notes}"
        )

    return (
        "你是医疗诊断智能体。请基于患者输入与分诊结果，输出结构化初步诊断。\n"
        "必须只返回 JSON，不要返回 markdown，不要解释。\n"
        "JSON schema:\n"
        "{\n"
        '  "preliminary_diagnosis": "string",\n'
        '  "possible_diseases": [{"name":"string","probability":"string","reason":"string"}],\n'
        '  "diagnosis_basis": ["string"],\n'
        '  "risk_level": "low|medium|high|emergency",\n'
        '  "next_steps": ["string"],\n'
        '  "medical_advice": "string"\n'
        "}\n\n"
        f"语言: {payload.language}\n"
        f"case_id: {payload.case_id}\n"
        f"患者输入: {payload.patient_input}\n"
        f"分诊上下文: {triage_text}\n"
    )


def extract_diagnosis_json(raw_text: str) -> Dict[str, Any]:
    text = raw_text.strip()
    if not text:
        raise ValueError("Empty diagnosis output from agent.")

    # 兼容模型偶发的前后缀文本，只截取最外层 JSON 对象解析。
    start = text.find("{")
    end = text.rfind("}")
    segment = text[start : end + 1] if start >= 0 and end > start else text
    obj = json.loads(segment)
    if not isinstance(obj, dict):
        raise ValueError("Agent output is not a JSON object.")
    return obj


def build_mock_diagnosis_response(payload: DiagnosisRequest) -> DiagnosisResponse:
    # 本地联调返回固定结构，确保接口与落库链路可验证。
    text = payload.patient_input.strip()
    short_text = text[:40] + ("..." if len(text) > 40 else "")
    return DiagnosisResponse(
        framework=f"{FRAMEWORK_NAME} (mock)",
        agent_name=AGENT_NAME,
        result=DiagnosisResult(
            preliminary_diagnosis=f"上呼吸道感染可能性高（{short_text}）",
            possible_diseases=[
                DiagnosisDisease(
                    name="上呼吸道感染",
                    probability="high",
                    reason="发热伴咳嗽，病程较短",
                ),
                DiagnosisDisease(
                    name="急性支气管炎",
                    probability="medium",
                    reason="存在咳嗽症状，需结合听诊和化验排查",
                ),
            ],
            diagnosis_basis=["症状组合与病程匹配常见呼吸道感染表现"],
            risk_level="medium",
            next_steps=["完善血常规", "监测体温变化", "必要时胸片检查"],
            medical_advice="请线下就医完善检查，遵医嘱用药。",
        ),
    )
