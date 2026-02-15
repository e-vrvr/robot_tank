from robot_brain.adapters.text import TextInputAdapter
from robot_brain.adapters.text import TextOutputAdapter


def test_text_input_adapter_reads_and_strips(monkeypatch) -> None:
    monkeypatch.setattr("builtins.input", lambda _prompt: "  hello  ")
    adapter = TextInputAdapter(prompt="x")
    assert adapter.read() == "hello"


def test_text_output_adapter_writes_to_stdout(capsys) -> None:
    adapter = TextOutputAdapter()
    adapter.write("hello")
    captured = capsys.readouterr()
    assert captured.out.strip() == "hello"
