"""Provider health probing utilities."""

from __future__ import annotations

from typing import Any

from robot_brain.providers.fallback import FallbackProviderChain


def provider_health_snapshot(provider: Any) -> dict[str, Any]:
    if isinstance(provider, FallbackProviderChain):
        members: list[dict[str, Any]] = []
        for name, item in provider.providers:
            probe = _probe(item)
            members.append({"name": name, **probe})
        any_healthy = any(member["healthy"] for member in members)
        return {
            "provider": "FallbackProviderChain",
            "healthy": any_healthy,
            "members": members,
        }

    probe = _probe(provider)
    return {"provider": provider.__class__.__name__, **probe}


def _probe(provider: Any) -> dict[str, Any]:
    method = getattr(provider, "healthcheck", None)
    if callable(method):
        try:
            result = method()
        except Exception as exc:  # noqa: BLE001
            return {"healthy": False, "detail": str(exc)}
        if isinstance(result, tuple) and len(result) == 2:
            healthy, detail = result
            return {"healthy": bool(healthy), "detail": str(detail)}
        return {"healthy": False, "detail": "Invalid healthcheck return format."}
    return {"healthy": True, "detail": "Healthcheck not implemented; assuming available."}
