import pytest

from robot_brain.capability_registry import CapabilityRegistry
from robot_brain.capability_registry import CommandListCapability
from robot_brain.models import ValidationOutcome


def test_capability_registry_register_and_lookup() -> None:
    registry = CapabilityRegistry()
    capability = _DummyCapability(capability_id="DUMMY")
    registry.register(capability)
    assert registry.get("DUMMY") is capability


def test_capability_registry_default_has_command_list() -> None:
    registry = CapabilityRegistry.with_defaults()
    capability = registry.get("COMMAND_LIST")
    assert isinstance(capability, CommandListCapability)


def test_capability_registry_missing_capability_raises() -> None:
    registry = CapabilityRegistry()
    with pytest.raises(KeyError, match="Capability 'MISSING' is not registered"):
        registry.get("MISSING")


class _DummyCapability:
    def __init__(self, capability_id: str) -> None:
        self.capability_id = capability_id

    def parse_and_validate(self, raw_json: str):
        _ = raw_json
        return {"ok": True}, ValidationOutcome(is_valid=True, errors=[])
