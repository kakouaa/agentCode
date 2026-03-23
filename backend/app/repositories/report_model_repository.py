"""报告智能体模型调用仓储（MAF + DeepSeek）。"""

from __future__ import annotations

import os

from agent_framework import Agent, Message
from agent_framework.openai import OpenAIChatClient


class ReportModelRepository:
    """负责调用报告智能体模型并返回文本结果。"""

    def __init__(self) -> None:
        api_key = os.getenv("DEEPSEEK_API_KEY")
        if not api_key:
            raise RuntimeError("Missing DEEPSEEK_API_KEY.")
        base_url = os.getenv("DEEPSEEK_BASE_URL", "https://api.deepseek.com/v1")
        model_id = os.getenv("DEEPSEEK_MODEL", "deepseek-chat")
        self._chat_client = OpenAIChatClient(
            model_id=model_id,
            api_key=api_key,
            base_url=base_url,
        )
        self._agent = Agent(
            self._chat_client,
            name="ReportAgent",
            instructions="你是医疗报告智能体。你必须只返回严格 JSON。",
        )

    async def run_report_completion(self, prompt: str) -> str:
        response = await self._agent.run(messages=[Message(role="user", text=prompt)])
        text = response.text
        if not text:
            raise RuntimeError("DeepSeek returned empty report content.")
        return text
