"""Robot profile definitions and lookup."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass(slots=True)
class RobotProfile:
    profile_id: str
    max_commands_per_turn: int
    max_distance_cm: int
    max_angle_deg: int
    max_wait_ms: int
    max_speed: float
    mapping_hints: dict[str, Any] = field(default_factory=dict)


_PROFILES: dict[str, RobotProfile] = {
    "default": RobotProfile(
        profile_id="default",
        max_commands_per_turn=10,
        max_distance_cm=200,
        max_angle_deg=360,
        max_wait_ms=60_000,
        max_speed=0.8,
        mapping_hints={"drive": "generic"},
    ),
    "freenove_tank_default": RobotProfile(
        profile_id="freenove_tank_default",
        max_commands_per_turn=12,
        max_distance_cm=150,
        max_angle_deg=180,
        max_wait_ms=30_000,
        max_speed=0.7,
        mapping_hints={"drive": "differential", "platform": "freenove_tank"},
    ),
    "pi5_rev_a": RobotProfile(
        profile_id="pi5_rev_a",
        max_commands_per_turn=12,
        max_distance_cm=150,
        max_angle_deg=180,
        max_wait_ms=30_000,
        max_speed=0.7,
        mapping_hints={"drive": "differential", "platform": "freenove_tank"},
    ),
    "pi5_rev_b": RobotProfile(
        profile_id="pi5_rev_b",
        max_commands_per_turn=12,
        max_distance_cm=150,
        max_angle_deg=180,
        max_wait_ms=30_000,
        max_speed=0.7,
        mapping_hints={"drive": "differential", "platform": "freenove_tank"},
    ),
}


def get_robot_profile(profile_id: str) -> RobotProfile:
    normalized = profile_id.strip()
    profile = _PROFILES.get(normalized)
    if profile is not None:
        return profile
    return _PROFILES["default"]
