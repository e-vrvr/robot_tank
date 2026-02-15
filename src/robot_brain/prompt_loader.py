"""Prompt file parsing and loading utilities."""

from __future__ import annotations

from dataclasses import dataclass
from hashlib import sha256
from pathlib import Path


class PromptFormatError(ValueError):
    """Raised when a prompt file has invalid header format."""


@dataclass(slots=True)
class PromptTemplate:
    prompt_id: str
    version: str
    body: str
    sha256: str
    path: str


def parse_prompt_text(text: str, source: str = "<memory>") -> PromptTemplate:
    """
    Parse prompt text with required front matter:

    ---
    id: prompt_id
    version: v1
    ---
    body...
    """
    marker = "---"
    lines = text.splitlines()
    if len(lines) < 4:
        raise PromptFormatError(f"{source}: prompt text too short.")
    if lines[0].strip() != marker:
        raise PromptFormatError(f"{source}: missing opening '---' header marker.")

    end_header_index = None
    for idx in range(1, len(lines)):
        if lines[idx].strip() == marker:
            end_header_index = idx
            break
    if end_header_index is None:
        raise PromptFormatError(f"{source}: missing closing '---' header marker.")

    header_lines = lines[1:end_header_index]
    body_lines = lines[end_header_index + 1 :]
    header = _parse_header_lines(header_lines, source)
    body = "\n".join(body_lines).strip()
    if not body:
        raise PromptFormatError(f"{source}: prompt body cannot be empty.")

    return PromptTemplate(
        prompt_id=header["id"],
        version=header["version"],
        body=body,
        sha256=sha256(text.encode("utf-8")).hexdigest(),
        path=source,
    )


def load_prompt_file(path: str | Path) -> PromptTemplate:
    file_path = Path(path)
    text = file_path.read_text(encoding="utf-8")
    return parse_prompt_text(text, source=str(file_path))


def _parse_header_lines(lines: list[str], source: str) -> dict[str, str]:
    header: dict[str, str] = {}
    for raw in lines:
        line = raw.strip()
        if not line:
            continue
        if ":" not in line:
            raise PromptFormatError(f"{source}: invalid header line '{raw}'.")
        key, value = line.split(":", 1)
        key = key.strip()
        value = value.strip()
        if not key or not value:
            raise PromptFormatError(f"{source}: invalid header line '{raw}'.")
        header[key] = value

    for required in ("id", "version"):
        if required not in header:
            raise PromptFormatError(f"{source}: missing header field '{required}'.")
    return header
