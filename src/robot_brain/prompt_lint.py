"""Prompt lint checks for prompt quality and contract compliance."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Iterable

from robot_brain.prompt_loader import load_prompt_file

_REQUIRED_PROMPTS = {
    "system_base": "ROBOT BRAIN",
    "intent_classification": "INTENT_CLASSIFICATION",
    "command_generation": "COMMAND_GENERATION",
    "fix_invalid_json": "FIX_INVALID_JSON",
    "smalltalk_response": "SMALLTALK",
}


@dataclass(slots=True)
class PromptLintIssue:
    path: str
    message: str


@dataclass(slots=True)
class PromptLintResult:
    issues: list[PromptLintIssue] = field(default_factory=list)

    @property
    def ok(self) -> bool:
        return not self.issues


def lint_prompts(prompts_dir: str | Path) -> PromptLintResult:
    root = Path(prompts_dir)
    result = PromptLintResult()
    if not root.exists():
        result.issues.append(PromptLintIssue(path=str(root), message="Prompt directory missing."))
        return result

    templates = []
    for file_path in _iter_prompt_files(root):
        try:
            template = load_prompt_file(file_path)
        except Exception as exc:  # noqa: BLE001
            result.issues.append(
                PromptLintIssue(path=str(file_path), message=f"Parse failed: {exc}")
            )
            continue
        templates.append((file_path, template))
        if not template.prompt_id.strip():
            result.issues.append(PromptLintIssue(path=str(file_path), message="Prompt id is empty."))
        if not template.version.strip():
            result.issues.append(PromptLintIssue(path=str(file_path), message="Prompt version is empty."))
        if not template.body.strip():
            result.issues.append(PromptLintIssue(path=str(file_path), message="Prompt body is empty."))

    _check_duplicate_ids(templates, result)
    _check_required_prompts(templates, result)
    return result


def _iter_prompt_files(root: Path) -> Iterable[Path]:
    files = [*root.glob("*.md"), *root.glob("*.txt")]
    return sorted(path for path in files if path.is_file())


def _check_duplicate_ids(templates, result: PromptLintResult) -> None:
    seen: dict[str, str] = {}
    for file_path, template in templates:
        existing = seen.get(template.prompt_id)
        if existing is not None:
            result.issues.append(
                PromptLintIssue(
                    path=str(file_path),
                    message=f"Duplicate prompt id '{template.prompt_id}' (already in {existing}).",
                )
            )
        else:
            seen[template.prompt_id] = str(file_path)


def _check_required_prompts(templates, result: PromptLintResult) -> None:
    by_id = {template.prompt_id: (file_path, template) for file_path, template in templates}
    for prompt_id, marker in _REQUIRED_PROMPTS.items():
        item = by_id.get(prompt_id)
        if item is None:
            result.issues.append(
                PromptLintIssue(
                    path=str(prompt_id), message="Required prompt id is missing."
                )
            )
            continue
        file_path, template = item
        if marker not in template.body.upper():
            result.issues.append(
                PromptLintIssue(
                    path=str(file_path),
                    message=f"Prompt body is missing required marker '{marker}'.",
                )
            )


def main() -> int:
    result = lint_prompts("prompts")
    if result.ok:
        print("Prompt lint: OK")
        return 0
    print("Prompt lint: FAILED")
    for issue in result.issues:
        print(f"- {issue.path}: {issue.message}")
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
