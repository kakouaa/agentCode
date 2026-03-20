from __future__ import annotations

import os

from agent_framework import Agent, Message
from agent_framework.openai import OpenAIChatClient


class DeepSeekRepository:
    def __init__(self) -> None:
        api_key = os.getenv("DEEPSEEK_API_KEY")
        if not api_key:
            raise RuntimeError("Missing DEEPSEEK_API_KEY.")
        base_url = os.getenv("DEEPSEEK_BASE_URL", "https://api.deepseek.com/v1")
        model_id = os.getenv("DEEPSEEK_MODEL", "deepseek-chat")
        # 使用 MAF 的 OpenAIChatClient，并通过 base_url 指向 DeepSeek 兼容接口。
        self._chat_client = OpenAIChatClient(
            model_id=model_id,
            api_key=api_key,
            base_url=base_url,
        )
        # 分诊 Agent 实例，后续统一通过 run 调用。
        self._agent = Agent(
            self._chat_client,
            name="TriageAgent",
            instructions="你是医疗分诊智能体。你必须只返回严格 JSON。",
        )

    async def run_triage_completion(self, prompt: str) -> str:
        # 通过 MAF Agent 执行一次分诊推理。
        response = await self._agent.run(messages=[Message(role="user", text=prompt)])
        text = response.text
        if not text:
            raise RuntimeError("DeepSeek returned empty content.")
        return text
