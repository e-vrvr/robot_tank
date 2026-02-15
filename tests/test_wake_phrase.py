from robot_brain.wake_phrase import parse_wake_phrase


def test_parse_wake_phrase_when_addressed() -> None:
    result = parse_wake_phrase("Hey tank, move forward 15cm", "tank")
    assert result.addressed is True
    assert result.normalized_text == "move forward 15cm"


def test_parse_wake_phrase_when_not_addressed() -> None:
    result = parse_wake_phrase("move forward 15cm", "tank")
    assert result.addressed is False
    assert result.normalized_text == "move forward 15cm"


def test_parse_wake_phrase_is_case_insensitive() -> None:
    result = parse_wake_phrase("HEY TANK: turn right 45", "tank")
    assert result.addressed is True
    assert result.normalized_text == "turn right 45"
