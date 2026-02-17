"""Deterministic eval runner for golden fixtures."""

from __future__ import annotations

from dataclasses import dataclass, field
import json
from pathlib import Path
from typing import Any

from robot_brain.prompt_registry import PromptRegistry
from robot_brain.providers.local_rule_based import LocalRuleBasedProvider
from robot_brain.services.classifier import IntentClassifierService
from robot_brain.services.command_generation import CommandGenerationService


@dataclass(slots=True)
class EvalCaseResult:
    suite: str
    case_id: str
    passed: bool
    message: str


@dataclass(slots=True)
class EvalSummary:
    total: int
    passed: int
    failed: int
    cases: list[EvalCaseResult] = field(default_factory=list)


def run_evals(
    *,
    prompts_dir: str | Path = "prompts",
    fixtures_dir: str | Path = "evals/fixtures",
) -> EvalSummary:
    registry = PromptRegistry(prompts_dir)
    registry.load()
    provider = LocalRuleBasedProvider()
    classifier = IntentClassifierService(provider=provider, prompt_registry=registry)
    generator = CommandGenerationService(provider=provider, prompt_registry=registry)

    cases: list[EvalCaseResult] = []
    cases.extend(_run_intent_suite(classifier, Path(fixtures_dir) / "intent_golden.json"))
    cases.extend(_run_command_suite(generator, Path(fixtures_dir) / "command_golden.json"))
    passed = sum(1 for item in cases if item.passed)
    failed = len(cases) - passed
    return EvalSummary(total=len(cases), passed=passed, failed=failed, cases=cases)


def _run_intent_suite(
    classifier: IntentClassifierService, fixture_path: Path
) -> list[EvalCaseResult]:
    payload = json.loads(fixture_path.read_text(encoding="utf-8"))
    results: list[EvalCaseResult] = []
    for item in payload:
        case_id = str(item["id"])
        expected = str(item["expected_intent"])
        observed, _, _ = classifier.classify(str(item["input"]), [])
        passed = observed.intent.value == expected
        message = f"expected={expected} observed={observed.intent.value}"
        results.append(
            EvalCaseResult(
                suite="intent",
                case_id=case_id,
                passed=passed,
                message=message,
            )
        )
    return results


def _run_command_suite(
    generator: CommandGenerationService, fixture_path: Path
) -> list[EvalCaseResult]:
    payload = json.loads(fixture_path.read_text(encoding="utf-8"))
    results: list[EvalCaseResult] = []
    for item in payload:
        case_id = str(item["id"])
        expected_type = str(item["expected_type"])
        generated = generator.generate(str(item["input"]), [])
        if generated.payload is None:
            results.append(
                EvalCaseResult(
                    suite="command",
                    case_id=case_id,
                    passed=False,
                    message="No payload generated.",
                )
            )
            continue

        observed_type = str(generated.payload.get("type"))
        passed = observed_type == expected_type
        observed_commands = generated.payload.get("commands", [])

        expected_commands = item.get("expected_commands")
        if isinstance(expected_commands, list):
            for index, expected_command in enumerate(expected_commands):
                if index >= len(observed_commands):
                    passed = False
                    break
                for key, value in expected_command.items():
                    if observed_commands[index].get(key) != value:
                        passed = False
                        break

        expected_min_commands = item.get("expected_min_commands")
        if isinstance(expected_min_commands, int):
            if len(observed_commands) < expected_min_commands:
                passed = False

        message = f"expected_type={expected_type} observed_type={observed_type}"
        results.append(
            EvalCaseResult(
                suite="command",
                case_id=case_id,
                passed=passed,
                message=message,
            )
        )
    return results


def main() -> int:
    summary = run_evals()
    print(f"Eval summary: total={summary.total} passed={summary.passed} failed={summary.failed}")
    for case in summary.cases:
        status = "PASS" if case.passed else "FAIL"
        print(f"[{status}] {case.suite}:{case.case_id} - {case.message}")
    return 0 if summary.failed == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
