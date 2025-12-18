from datetime import datetime
from typing import Dict, List, Optional

from .schemas import Case, CaseCreate, Message, MessageCreate, RunResult


class CaseStore:
    """In-memory store to keep the API runnable without external deps."""

    def __init__(self) -> None:
        self._cases: Dict[int, Case] = {}
        self._messages: Dict[int, List[Message]] = {}
        self._seq: int = 1

    def list_cases(self) -> List[Case]:
        return list(self._cases.values())

    def create_case(self, payload: CaseCreate) -> Case:
        case = Case(id=self._seq, **payload.dict())
        self._cases[self._seq] = case
        self._seq += 1
        return case

    def get_case(self, case_id: int) -> Optional[Case]:
        return self._cases.get(case_id)

    def update_case(self, case_id: int, payload: CaseCreate) -> Optional[Case]:
        if case_id not in self._cases:
            return None
        updated = Case(id=case_id, **payload.dict())
        self._cases[case_id] = updated
        return updated

    def delete_case(self, case_id: int) -> bool:
        if case_id in self._cases:
            del self._cases[case_id]
            self._messages.pop(case_id, None)
            return True
        return False

    def add_message(self, case_id: int, payload: MessageCreate) -> Optional[Message]:
        if case_id not in self._cases:
            return None
        message_list = self._messages.setdefault(case_id, [])
        message_id = len(message_list) + 1
        message = Message(
            id=message_id,
            created_at=datetime.utcnow(),
            **payload.dict(),
        )
        message_list.append(message)
        return message

    def list_messages(self, case_id: int) -> Optional[List[Message]]:
        if case_id not in self._cases:
            return None
        return list(self._messages.get(case_id, []))

    def run_once(self, case_id: int) -> Optional[RunResult]:
        if case_id not in self._cases:
            return None
        return RunResult(
            intake=[
                "Presenting complaint captured",
                "Key history points requested",
            ],
            differentials=[
                "Upper respiratory infection",
                "Bronchitis",
            ],
            next_steps=[
                "Recommend CBC",
                "Monitor symptoms for 24 hours",
            ],
            risk_flags=["Escalate if fever exceeds 39C"],
            disclaimer="Placeholder output for demo purposes; not medical advice.",
        )


store = CaseStore()

