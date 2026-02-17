"""Provider fallback chain for resilient local-first inference."""

from __future__ import annotations

from typing import Any

from robot_brain.models import LLMResponse


class FallbackProviderChain:
    def __init__(self, providers: list[tuple[str, Any]]) -> None:
        if not providers:
            raise ValueError("FallbackProviderChain requires at least one provider.")
        self.providers = providers
        self.last_provider_name: str | None = None

    def complete(
        self,
        *,
        prompt: str,
        user_input: str,
        context: list[dict[str, str]],
        temperature: float,
    ) -> LLMResponse:
        failures: list[str] = []
        for name, provider in self.providers:
            try:
                response = provider.complete(
                    prompt=prompt,
                    user_input=user_input,
                    context=context,
                    temperature=temperature,
                )
                self.last_provider_name = name
                raw = response.raw if isinstance(response.raw, dict) else {}
                response.raw = {
                    **raw,
                    "provider_name": name,
                    "fallback_chain_size": len(self.providers),
                }
                return response
            except Exception as exc:  # noqa: BLE001
                failures.append(f"{name}: {exc}")

        detail = "; ".join(failures) if failures else "unknown failure"
        raise RuntimeError(f"All providers failed in fallback chain. {detail}")
