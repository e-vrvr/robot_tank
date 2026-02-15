"""Persistent robot identity storage."""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path


@dataclass(slots=True)
class RobotIdentity:
    robot_name: str


class RobotIdentityStore:
    def __init__(
        self,
        path: str | Path = "config/robot_identity.json",
        *,
        default_name: str = "tank",
    ) -> None:
        self.path = Path(path)
        self.default_name = default_name
        self.path.parent.mkdir(parents=True, exist_ok=True)

    def get(self) -> RobotIdentity:
        payload = self._load_payload()
        name = str(payload.get("robot_name", self.default_name)).strip()
        if not name:
            name = self.default_name
        return RobotIdentity(robot_name=name)

    def get_name(self) -> str:
        return self.get().robot_name

    def set_name(self, robot_name: str) -> RobotIdentity:
        name = robot_name.strip()
        if not name:
            raise ValueError("robot_name cannot be empty")
        payload = {"robot_name": name}
        self.path.write_text(json.dumps(payload, ensure_ascii=True, indent=2), encoding="utf-8")
        return RobotIdentity(robot_name=name)

    def _load_payload(self) -> dict[str, str]:
        if not self.path.exists():
            return {"robot_name": self.default_name}
        raw = self.path.read_text(encoding="utf-8")
        try:
            data = json.loads(raw)
        except json.JSONDecodeError:
            return {"robot_name": self.default_name}
        if not isinstance(data, dict):
            return {"robot_name": self.default_name}
        return {str(k): str(v) for k, v in data.items()}
