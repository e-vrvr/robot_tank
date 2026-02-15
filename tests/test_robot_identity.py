from pathlib import Path

import pytest

from robot_brain.robot_identity import RobotIdentityStore


def test_robot_identity_store_returns_default_when_missing(tmp_path: Path) -> None:
    store = RobotIdentityStore(tmp_path / "robot_identity.json", default_name="ranger")
    assert store.get_name() == "ranger"


def test_robot_identity_store_persists_name_updates(tmp_path: Path) -> None:
    path = tmp_path / "robot_identity.json"
    store = RobotIdentityStore(path, default_name="tank")
    store.set_name("buster")

    second_store = RobotIdentityStore(path, default_name="tank")
    assert second_store.get_name() == "buster"


def test_robot_identity_store_rejects_empty_name(tmp_path: Path) -> None:
    store = RobotIdentityStore(tmp_path / "robot_identity.json")
    with pytest.raises(ValueError, match="cannot be empty"):
        store.set_name("   ")
