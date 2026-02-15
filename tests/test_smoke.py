from robot_brain import __version__
from robot_brain.cli import RobotBrainCLI


def test_package_version_is_set() -> None:
    assert __version__ == "0.1.0"


def test_cli_class_is_importable() -> None:
    assert RobotBrainCLI is not None
