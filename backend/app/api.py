from fastapi import APIRouter, HTTPException

from .schemas import Case, CaseCreate, Message, MessageCreate, RunResult
from .store import store

router = APIRouter()


@router.post("/cases", response_model=Case)
def create_case(payload: CaseCreate) -> Case:
    return store.create_case(payload)


@router.get("/cases", response_model=list[Case])
def list_cases() -> list[Case]:
    return store.list_cases()


@router.get("/cases/{case_id}", response_model=Case)
def get_case(case_id: int) -> Case:
    case = store.get_case(case_id)
    if not case:
        raise HTTPException(status_code=404, detail="Case not found")
    return case


@router.put("/cases/{case_id}", response_model=Case)
def update_case(case_id: int, payload: CaseCreate) -> Case:
    case = store.update_case(case_id, payload)
    if not case:
        raise HTTPException(status_code=404, detail="Case not found")
    return case


@router.delete("/cases/{case_id}")
def delete_case(case_id: int) -> dict[str, bool]:
    deleted = store.delete_case(case_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="Case not found")
    return {"deleted": True}


@router.post("/cases/{case_id}/messages", response_model=Message)
def add_message(case_id: int, payload: MessageCreate) -> Message:
    message = store.add_message(case_id, payload)
    if not message:
        raise HTTPException(status_code=404, detail="Case not found")
    return message


@router.get("/cases/{case_id}/messages", response_model=list[Message])
def list_messages(case_id: int) -> list[Message]:
    messages = store.list_messages(case_id)
    if messages is None:
        raise HTTPException(status_code=404, detail="Case not found")
    return messages


@router.post("/cases/{case_id}/runs", response_model=RunResult)
def run_case(case_id: int) -> RunResult:
    result = store.run_once(case_id)
    if not result:
        raise HTTPException(status_code=404, detail="Case not found")
    return result

