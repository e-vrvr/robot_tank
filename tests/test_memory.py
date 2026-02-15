import pytest

from robot_brain.memory import RollingMemoryStore


def test_memory_retains_most_recent_messages() -> None:
    memory = RollingMemoryStore(max_messages=3)
    memory.add_user_message("u1")
    memory.add_assistant_message("a1")
    memory.add_user_message("u2")
    memory.add_assistant_message("a2")

    window = memory.get_context_window()
    assert len(window) == 3
    assert window[0]["content"] == "a1"
    assert window[-1]["content"] == "a2"


def test_memory_requires_positive_window() -> None:
    with pytest.raises(ValueError):
        RollingMemoryStore(max_messages=0)
