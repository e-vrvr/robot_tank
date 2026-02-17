"""Capability registry for pluggable command families."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol

from robot_brain.command_schema import parse_and_validate_command_list
from robot_brain.models import ValidationOutcome


class Capability(Protocol):
    capability_id: str

    def parse_and_validate(
        self, raw_json: str
    ) -> tuple[dict[str, object] | None, ValidationOutcome]:
        """Parse and validate raw model output into an executable payload."""


@dataclass(slots=True)
class CommandListCapability:
    capability_id: str = "COMMAND_LIST"

    def parse_and_validate(
        self, raw_json: str
    ) -> tuple[dict[str, object] | None, ValidationOutcome]:
        payload, outcome = parse_and_validate_command_list(raw_json)
        if payload is None:
            return None, outcome
        return payload, outcome


class CapabilityRegistry:
    def __init__(self) -> None:
        self._capabilities: dict[str, Capability] = {}

    def register(self, capability: Capability) -> None:
        self._capabilities[capability.capability_id] = capability

    def get(self, capability_id: str) -> Capability:
        capability = self._capabilities.get(capability_id)
        if capability is None:
            raise KeyError(f"Capability '{capability_id}' is not registered.")
        return capability

    def parse_and_validate(
        self, capability_id: str, raw_json: str
    ) -> tuple[dict[str, object] | None, ValidationOutcome]:
        capability = self.get(capability_id)
        return capability.parse_and_validate(raw_json)

    @classmethod
    def with_defaults(cls) -> "CapabilityRegistry":
        registry = cls()
        registry.register(CommandListCapability())
        return registry
