"""Native Ollama provider integration."""

from __future__ import annotations

import json
from typing import Any
from urllib import error
from urllib import request

from robot_brain.models import LLMResponse
from robot_brain.models import LLMUsage


class OllamaProvider:
    def __init__(
        self,
        *,
        base_url: str = "http://localhost:11434",
        model: str = "qwen2.5:7b",
        timeout_seconds: int = 60,
    ) -> None:
        self.base_url = base_url.rstrip("/")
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
        payload = _build_payload(
            model=self.model,
            prompt=prompt,
            user_input=user_input,
            context=context,
            temperature=temperature,
        )
        req = request.Request(
            url=f"{self.base_url}/api/chat",
            data=json.dumps(payload).encode("utf-8"),
            method="POST",
            headers={"Content-Type": "application/json"},
        )
        try:
            with request.urlopen(req, timeout=self.timeout_seconds) as resp:
                data = json.loads(resp.read().decode("utf-8"))
        except error.URLError as exc:
            raise RuntimeError(
                f"Ollama request failed. Is Ollama running at {self.base_url}?"
            ) from exc

        message = data.get("message", {})
        content = message.get("content")
        if not isinstance(content, str):
            raise RuntimeError("Ollama response missing message content.")

        prompt_eval = data.get("prompt_eval_count")
        eval_count = data.get("eval_count")
        total_tokens = None
        if isinstance(prompt_eval, int) and isinstance(eval_count, int):
            total_tokens = prompt_eval + eval_count

        return LLMResponse(
            text=content,
            model=str(data.get("model", self.model)),
            usage=LLMUsage(
                prompt_tokens=prompt_eval if isinstance(prompt_eval, int) else None,
                completion_tokens=eval_count if isinstance(eval_count, int) else None,
                total_tokens=total_tokens,
            ),
            raw=data,
        )

    def healthcheck(self) -> tuple[bool, str]:
        req = request.Request(
            url=f"{self.base_url}/api/tags",
            method="GET",
        )
        try:
            with request.urlopen(req, timeout=min(self.timeout_seconds, 5)) as resp:
                if getattr(resp, "status", 200) >= 400:
                    return False, f"Ollama health endpoint returned status {resp.status}."
        except error.URLError as exc:
            return False, f"Ollama unreachable at {self.base_url}: {exc.reason}"
        return True, "Ollama reachable."


def _build_payload(
    *,
    model: str,
    prompt: str,
    user_input: str,
    context: list[dict[str, str]],
    temperature: float,
) -> dict[str, Any]:
    messages: list[dict[str, str]] = [{"role": "system", "content": prompt}]
    messages.extend(context)
    messages.append({"role": "user", "content": user_input})

    payload: dict[str, Any] = {
        "model": model,
        "messages": messages,
        "stream": False,
        "options": {"temperature": temperature},
    }
    if _should_force_json(prompt):
        payload["format"] = "json"
    return payload


def _should_force_json(prompt: str) -> bool:
    upper = prompt.upper()
    return any(
        token in upper
        for token in ("INTENT_CLASSIFICATION", "COMMAND_GENERATION", "FIX_INVALID_JSON")
    )
