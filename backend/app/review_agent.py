"""审核智能体提示词与输出解析模块。"""

from __future__ import annotations

import json
from typing import Any, Dict, Optional

from .schemas import (
    DiagnosisRunResponse,
    ReviewRequest,
    ReviewResponse,
    ReviewResult,
)


FRAMEWORK_NAME = "Microsoft Agent Framework + DeepSeek"
AGENT_NAME = "ReviewAgent"


def build_review_prompt(
    payload: ReviewRequest,
    diagnosis_context: Optional[DiagnosisRunResponse],
) -> str:
    """构建审核智能体输入提示词。"""
    diagnosis_text = "无"
    if diagnosis_context is not None:
        diagnosis_result = diagnosis_context.diagnosis.result
        disease_summary = "；".join(
            [f"{d.name}|{d.probability}|{d.reason}" for d in diagnosis_result.possible_diseases]
        )
        diagnosis_text = (
            f"初步诊断:{diagnosis_result.preliminary_diagnosis}; "
            f"候选疾病:{disease_summary}; "
            f"诊断依据:{'；'.join(diagnosis_result.diagnosis_basis)}; "
            f"风险等级:{diagnosis_result.risk_level}; "
            f"下一步:{'；'.join(diagnosis_result.next_steps)}; "
            f"建议:{diagnosis_result.medical_advice}"
        )

    return (
        "你是医疗审核智能体。请审核诊断结论的安全性与逻辑一致性，给出结构化审核意见。\n"
        "必须只返回 JSON，不要返回 markdown，不要解释。\n"
        "JSON schema:\n"
        "{\n"
        '  "risk_level": "low|medium|high|emergency",\n'
        '  "logic_consistency": "pass|warn|fail",\n'
        '  "safety_flags": ["string"],\n'
        '  "hallucination_flags": ["string"],\n'
        '  "review_comments": "string",\n'
        '  "revised_advice": "string"\n'
        "}\n\n"
        f"语言: {payload.language}\n"
        f"case_id: {payload.case_id}\n"
        f"审核输入: {payload.review_input}\n"
        f"诊断上下文: {diagnosis_text}\n"
    )


def extract_review_json(raw_text: str) -> Dict[str, Any]:
    """从模型输出中提取 JSON 并转换为字典。"""
    text = raw_text.strip()
    if not text:
        raise ValueError("Empty review output from agent.")

    start = text.find("{")
    end = text.rfind("}")
    segment = text[start : end + 1] if start >= 0 and end > start else text
    obj = json.loads(segment)
    if not isinstance(obj, dict):
        raise ValueError("Agent output is not a JSON object.")
    return obj


def build_mock_review_response(payload: ReviewRequest) -> ReviewResponse:
    """构建本地联调的固定审核输出。"""
    short_input = payload.review_input[:40] + ("..." if len(payload.review_input) > 40 else "")
    return ReviewResponse(
        framework=f"{FRAMEWORK_NAME} (mock)",
        agent_name=AGENT_NAME,
        result=ReviewResult(
            risk_level="medium",
            logic_consistency="warn",
            safety_flags=["缺少关键生命体征信息，建议补充体温与血氧"],
            hallucination_flags=["诊断依据缺少客观化验结果支撑"],
            review_comments=f"审核提示：当前诊断结论证据不足（{short_input}）。",
            revised_advice="建议线下就医完善血常规与影像检查后再确认诊断。",
        ),
    )
