from __future__ import annotations

import os

from agent_framework import Agent, Message
from agent_framework.openai import OpenAIChatClient


class DiagnosisModelRepository:
    def __init__(self) -> None:
        api_key = os.getenv("DEEPSEEK_API_KEY")
        if not api_key:
            raise RuntimeError("Missing DEEPSEEK_API_KEY.")
        base_url = os.getenv("DEEPSEEK_BASE_URL", "https://api.deepseek.com/v1")
        model_id = os.getenv("DEEPSEEK_MODEL", "deepseek-chat")
        # 通过 MAF OpenAI 兼容客户端接入 DeepSeek 模型。
        self._chat_client = OpenAIChatClient(
            model_id=model_id,
            api_key=api_key,
            base_url=base_url,
        )
        # 诊断智能体实例，由 MAF 统一调度执行。
        self._agent = Agent(
            self._chat_client,
            name="DiagnosisAgent",
            instructions="你是医疗诊断智能体。你必须只返回严格 JSON。",
        )

    async def run_diagnosis_completion(self, prompt: str) -> str:
        # 执行一次诊断推理并返回文本结果。
        response = await self._agent.run(messages=[Message(role="user", text=prompt)])
        text = response.text
        if not text:
            raise RuntimeError("DeepSeek returned empty diagnosis content.")
        return text
