"""OpenAI-compatible provider adapter (swap-in ready)."""

from __future__ import annotations

import json
import os
from typing import Any
from urllib import request

from robot_brain.models import LLMResponse
from robot_brain.models import LLMUsage


class OpenAICompatibleProvider:
    def __init__(
        self,
        *,
        base_url: str | None = None,
        api_key: str | None = None,
        model: str = "gpt-4o-mini",
        timeout_seconds: int = 30,
    ) -> None:
        self.base_url = (base_url or os.getenv("OPENAI_BASE_URL") or "https://api.openai.com").rstrip(
            "/"
        )
        self.api_key = api_key or os.getenv("OPENAI_API_KEY")
        self.model = model
        self.timeout_seconds = timeout_seconds

    def complete(
        self,
        *,
        prompt: str,
        user_input: str,
        context: list[dict[str, str]],
        temperature: float,
    ) -> LLMResponse:
        if not self.api_key:
            raise RuntimeError("OPENAI_API_KEY is required for OpenAICompatibleProvider.")

        messages = [{"role": "system", "content": prompt}]
        messages.extend(context)
        messages.append({"role": "user", "content": user_input})

        payload = {
            "model": self.model,
            "messages": messages,
            "temperature": temperature,
        }
        body = json.dumps(payload).encode("utf-8")
        req = request.Request(
            url=f"{self.base_url}/v1/chat/completions",
            data=body,
            method="POST",
            headers={
                "Authorization": f"Bearer {self.api_key}",
                "Content-Type": "application/json",
            },
        )
        with request.urlopen(req, timeout=self.timeout_seconds) as resp:
            response_data = json.loads(resp.read().decode("utf-8"))

        usage = response_data.get("usage", {})
        content = _extract_content(response_data)
        return LLMResponse(
            text=content,
            model=str(response_data.get("model", self.model)),
            usage=LLMUsage(
                prompt_tokens=usage.get("prompt_tokens"),
                completion_tokens=usage.get("completion_tokens"),
                total_tokens=usage.get("total_tokens"),
            ),
            raw=response_data,
        )

    def healthcheck(self) -> tuple[bool, str]:
        if not self.api_key:
            return False, "OPENAI_API_KEY missing."
        return True, "API key configured."


def _extract_content(response_data: dict[str, Any]) -> str:
    choices = response_data.get("choices", [])
    if not choices:
        raise RuntimeError("Provider returned no choices.")
    message = choices[0].get("message", {})
    content = message.get("content")
    if not isinstance(content, str):
        raise RuntimeError("Provider response content is missing or not a string.")
    return content
