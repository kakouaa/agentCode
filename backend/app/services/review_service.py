"""审核智能体业务编排服务。"""

from __future__ import annotations

from datetime import datetime
from typing import Optional

from ..review_agent import (
    AGENT_NAME,
    FRAMEWORK_NAME,
    build_mock_review_response,
    build_review_prompt,
    extract_review_json,
)
from ..repositories import (
    DiagnosisRepository,
    ReviewModelRepository,
    ReviewRepository,
)
from ..schemas import ReviewRequest, ReviewResponse, ReviewResult, ReviewRunResponse


class ReviewService:
    """负责审核智能体运行、校验与落库。"""

    def __init__(
        self,
        review_model_repository: Optional[ReviewModelRepository] = None,
        review_repository: Optional[ReviewRepository] = None,
        diagnosis_repository: Optional[DiagnosisRepository] = None,
    ) -> None:
        self._review_model_repository = review_model_repository
        self._review_repository = review_repository or ReviewRepository()
        self._diagnosis_repository = diagnosis_repository or DiagnosisRepository()

    async def run(self, payload: ReviewRequest) -> Optional[ReviewRunResponse]:
        started_at = datetime.utcnow()
        diagnosis_context = self._diagnosis_repository.get_latest_diagnosis_result(case_id=payload.case_id)

        if payload.review_input.startswith("[mock]"):
            review = build_mock_review_response(payload)
        else:
            if self._review_model_repository is None:
                self._review_model_repository = ReviewModelRepository()
            prompt = build_review_prompt(payload, diagnosis_context)
            content = await self._review_model_repository.run_review_completion(prompt)
            parsed = extract_review_json(content)
            review_result = ReviewResult(**parsed)
            review = ReviewResponse(
                framework=FRAMEWORK_NAME,
                agent_name=AGENT_NAME,
                result=review_result,
            )

        duration_ms = int((datetime.utcnow() - started_at).total_seconds() * 1000)
        return self._review_repository.save_review_result(
            case_id=payload.case_id,
            review_input=payload.review_input,
            review=review,
            duration_ms=duration_ms,
        )

    def get_latest_result(self, case_id: int) -> Optional[ReviewRunResponse]:
        return self._review_repository.get_latest_review_result(case_id=case_id)
