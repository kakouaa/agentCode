"""运行编排服务。"""

from __future__ import annotations

from typing import Optional

from fastapi import BackgroundTasks

from ..schemas import RunCreateRequest, RunCreated
from ..store import CaseStore, store


class RunService:
    """负责会话运行任务创建与后台执行。"""

    def __init__(self, case_store: Optional[CaseStore] = None) -> None:
        self._case_store = case_store or store

    def create_run(
        self,
        *,
        case_id: int,
        user_id: int,
        background_tasks: BackgroundTasks,
        payload: Optional[RunCreateRequest] = None,
    ) -> Optional[RunCreated]:
        """创建运行记录并投递后台执行任务。"""
        _ = payload
        record = self._case_store.create_run(case_id, user_id=user_id)
        if record is None:
            return None

        background_tasks.add_task(self.execute_run, case_id, record.run_id)
        return RunCreated(run_id=record.run_id)

    def execute_run(self, case_id: int, run_id: str) -> None:
        """执行单次运行状态机。"""
        if not self._case_store.mark_run_running(case_id, run_id):
            return

        output = self._case_store.run_once(case_id)
        if output is None:
            self._case_store.mark_run_failed(case_id, run_id, "Case not found")
            return
        self._case_store.mark_run_succeeded(case_id, run_id, output)
