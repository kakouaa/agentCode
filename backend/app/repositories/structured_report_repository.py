"""诊断结果结构化报告字段处理工具。"""

from __future__ import annotations

from typing import Any, Dict, Optional

DIAGNOSIS_RESULT_KEYS = {
    "preliminary_diagnosis",
    "possible_diseases",
    "diagnosis_basis",
    "risk_level",
    "next_steps",
    "medical_advice",
}


def _is_mapping(value: Any) -> bool:
    """判断对象是否为字典映射。"""
    return isinstance(value, dict)


def _find_diagnosis_payload(node: Any) -> Optional[Dict[str, Any]]:
    """递归查找可用于 DiagnosisResponse 校验的诊断载荷。"""
    if not _is_mapping(node):
        return None

    required_keys = {"framework", "agent_name", "result"}
    result = node.get("result")
    if (
        required_keys.issubset(node.keys())
        and _is_mapping(result)
        and DIAGNOSIS_RESULT_KEYS.issubset(result.keys())
    ):
        return {
            "framework": node["framework"],
            "agent_name": node["agent_name"],
            "result": node["result"],
        }

    for value in node.values():
        if _is_mapping(value):
            found = _find_diagnosis_payload(value)
            if found is not None:
                return found
    return None


def _find_named_payload(node: Any, target_key: str) -> Optional[Dict[str, Any]]:
    """递归查找指定 key 对应的结构化载荷。"""
    if not _is_mapping(node):
        return None

    target_value = node.get(target_key)
    if _is_mapping(target_value):
        return target_value

    for value in node.values():
        if _is_mapping(value):
            found = _find_named_payload(value, target_key)
            if found is not None:
                return found
    return None


def extract_diagnosis_payload(structured_report: Any) -> Optional[Dict[str, Any]]:
    """从 diagnosis_result.structured_report 中提取诊断载荷。"""
    return _find_diagnosis_payload(structured_report)


def extract_review_payload(structured_report: Any) -> Optional[Dict[str, Any]]:
    """从 diagnosis_result.structured_report 中提取审核载荷。"""
    return _find_named_payload(structured_report, "review")


def extract_report_payload(structured_report: Any) -> Optional[Dict[str, Any]]:
    """从 diagnosis_result.structured_report 中提取报告载荷。"""
    return _find_named_payload(structured_report, "report")


def merge_structured_report_for_review(
    *,
    existing_structured_report: Any,
    review_payload: Dict[str, Any],
) -> Dict[str, Any]:
    """写入审核结果时，保持诊断主体结构稳定并保留已存在报告。"""
    diagnosis_payload = extract_diagnosis_payload(existing_structured_report)
    if diagnosis_payload is None:
        raise ValueError("Missing diagnosis payload in structured_report.")

    merged: Dict[str, Any] = dict(diagnosis_payload)
    merged["review"] = review_payload

    report_payload = extract_report_payload(existing_structured_report)
    if report_payload is not None:
        merged["report"] = report_payload

    return merged


def merge_structured_report_for_report(
    *,
    existing_structured_report: Any,
    report_payload: Dict[str, Any],
) -> Dict[str, Any]:
    """写入报告结果时，保持诊断主体结构稳定并保留已存在审核。"""
    diagnosis_payload = extract_diagnosis_payload(existing_structured_report)
    if diagnosis_payload is None:
        raise ValueError("Missing diagnosis payload in structured_report.")

    merged: Dict[str, Any] = dict(diagnosis_payload)

    review_payload = extract_review_payload(existing_structured_report)
    if review_payload is not None:
        merged["review"] = review_payload

    merged["report"] = report_payload
    return merged
