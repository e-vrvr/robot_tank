from robot_brain.provider_health import provider_health_snapshot
from robot_brain.providers.fallback import FallbackProviderChain


def test_provider_health_snapshot_for_single_provider() -> None:
    snapshot = provider_health_snapshot(_HealthyProvider())
    assert snapshot["provider"] == "_HealthyProvider"
    assert snapshot["healthy"] is True
    assert "detail" in snapshot


def test_provider_health_snapshot_for_fallback_chain() -> None:
    snapshot = provider_health_snapshot(
        FallbackProviderChain(
            providers=[
                ("primary", _UnhealthyProvider()),
                ("secondary", _HealthyProvider()),
            ]
        )
    )
    assert snapshot["provider"] == "FallbackProviderChain"
    assert snapshot["healthy"] is True
    members = snapshot["members"]
    assert members[0]["name"] == "primary"
    assert members[0]["healthy"] is False
    assert members[1]["name"] == "secondary"
    assert members[1]["healthy"] is True


class _HealthyProvider:
    def healthcheck(self) -> tuple[bool, str]:
        return True, "ok"


class _UnhealthyProvider:
    def healthcheck(self) -> tuple[bool, str]:
        return False, "down"
