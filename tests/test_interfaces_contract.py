from robot_brain.interfaces import AuditSink
from robot_brain.interfaces import CommandExecutor
from robot_brain.interfaces import InputAdapter
from robot_brain.interfaces import LLMProvider
from robot_brain.interfaces import MemoryStore
from robot_brain.interfaces import OutputAdapter
from robot_brain.models import ExecutionOutcome
from robot_brain.models import LLMResponse


class _DummyInput:
    def read(self) -> str:
        return "hi"


class _DummyOutput:
    def write(self, message: str) -> None:
        _ = message


class _DummyProvider:
    def complete(self, *, prompt: str, user_input: str, context, temperature: float):
        _ = (prompt, user_input, context, temperature)
        return LLMResponse(text="{}", model="dummy")


class _DummyExecutor:
    def execute(self, commands, dry_run: bool):
        _ = (commands, dry_run)
        return ExecutionOutcome(executed=True, dry_run=True)


class _DummyMemory:
    def __init__(self) -> None:
        self.items = []

    def add_user_message(self, content: str) -> None:
        self.items.append({"role": "user", "content": content})

    def add_assistant_message(self, content: str) -> None:
        self.items.append({"role": "assistant", "content": content})

    def get_context_window(self):
        return self.items


class _DummySink:
    def write(self, record):
        _ = record


def test_protocol_runtime_checks() -> None:
    assert isinstance(_DummyInput(), InputAdapter)
    assert isinstance(_DummyOutput(), OutputAdapter)
    assert isinstance(_DummyProvider(), LLMProvider)
    assert isinstance(_DummyExecutor(), CommandExecutor)
    assert isinstance(_DummyMemory(), MemoryStore)
    assert isinstance(_DummySink(), AuditSink)
