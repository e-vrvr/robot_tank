# PROJECT_STATE

## Current Goal (MVP)
Deliver a local terminal Robot Brain that supports smalltalk and robot-action requests, validates strict JSON commands before mock execution, and persists auditable decision records for each turn.

## Task Tracking Source
- Source of truth: `tasks.yaml`
- Deterministic selection rule: pick the lowest-id unfinished task whose dependencies are all finished.

## Last Completed Task
- `T0110` Prompt contract for cmd-only command objects.

## Next Selected Task
- None. All tasks in `tasks.yaml` are currently marked finished.
- Why next: no unfinished runnable tasks remain.

## What Works
- Core package scaffold and import smoke test.
- Strict command schema parser/validator with tests.
- Prompt parser and reloadable prompt registry with tests.
- Protocol-based interfaces for adapters/providers/executor/memory/audit.
- Rolling memory store and mock executor with tests.
- JSONL and SQLite audit sinks with tests.
- Local rule-based provider and OpenAI-compatible provider skeleton with tests.
- Intent classifier, command generation (+ retry), and smalltalk services with tests.
- Engine orchestration for one-turn flow with tests for smalltalk, action execution, and invalid-command refusal.
- Default prompt set now exists in `prompts/` with required IDs and registry test coverage.
- Runtime config loader implemented for `.env` + `config/runtime.toml` with precedence and tests.
- Structured JSON logging implemented with `session_id` and `turn_id` correlation fields.
- CLI loop implemented with `/help`, `/reload-prompts`, `/quit`, turn IDs, and action echo output.
- Provider selection now switches between local and OpenAI-compatible implementations via runtime config.
- README now documents architecture, code organization, public interfaces, runbook, and Mermaid flow.
- Dedicated architecture doc added at `docs/ARCHITECTURE.md` with module map and Mermaid component diagram.
- Added `.env.example`, `config/runtime.toml`, and `Makefile` run/test/compile targets.
- Final verification commands executed:
  - `python3 -m pytest -q` (failed: pytest missing)
  - `make compile` (passed)
  - `PYTHONPATH=src python3 -m robot_brain.cli` with `/quit` input (passed)
- Added native Ollama provider at `src/robot_brain/providers/ollama.py` using `/api/chat`.
- Added provider tests for payload JSON mode, token usage parsing, and connection/content failures.
- Config and bootstrap now support `provider_kind=ollama` with `OLLAMA_BASE_URL` and `OLLAMA_MODEL`.
- README, architecture docs, `.env.example`, and default runtime config now target Ollama-first usage.
- Ollama integration verification commands executed:
  - `python3 -m pytest -q` (failed: pytest missing)
  - `python3 -m compileall -q src tests` (passed)
  - `PYTHONPATH=src python3 -m robot_brain.cli` with `/quit` input (passed)
- Added `docs/FREENOVE_PLACEHOLDER.md` with placeholder control flow, logging checkpoints, and teachable robot-name plan.
- Added Freenove placeholder config keys and validation (`RB_FREENOVE_*`, hardware TOML block) plus parsing tests.
- Added Freenove mapping module translating validated commands into placeholder motor/turn/pause/say operations with tests.
- Added `FreenovePlaceholderExecutor` that logs arrived parsed commands and planned operations without hardware writes.
- Added executor tests for supported command mapping coverage, dry-run/non-dry behavior, and structured event logging.
- Bootstrap now selects `MockExecutor` or `FreenovePlaceholderExecutor` based on runtime config.
- CLI now supports `/hardware-status` with executor/profile/dry-run output and tests.
- Decision records now include `hardware_target` metadata and `mapped_action_summary` for executed actions.
- Command-generation prompt now includes Freenove-specific safe defaults for speed and turn-angle guidance.
- Added Freenove runbooks for laptop and Raspberry Pi 5 placeholder usage, with verification checklist.
- Added persistent robot identity store with default-name fallback and name update persistence tests.
- CLI now supports `/robot-name` and `/set-robot-name <name>` with structured meta-event logging.
- Wake phrase parsing (`hey <robot_name>, ...`) now preprocesses text before intent handling.
- Structured logging now includes raw input, wake phrase parsing, command validation, parsed command list, and execution summary events.
- Added integration test for `Hey <robot_name> ... move/turn` flow covering JSON commands, validation, and debug logs.
- Engine now refuses `UNSUPPORTED` intent requests explicitly (no smalltalk fallback, no execution) and persists `REFUSE_UNSUPPORTED_REQUEST` in audit records.
- Added engine logging assertions verifying `unsupported_intent_refused` is emitted and no execution event is logged on unsupported requests.
- Updated README and architecture docs to include unsupported-intent refusal semantics and audit/logging behavior.
- Added `SafetyPolicy` enforcement before execution; commands can now be refused even after schema-valid JSON if limits are exceeded.
- Added safety unit tests and engine refusal test coverage for safety-policy-blocked command execution.
- Added in-memory emergency stop latch, CLI commands (`/estop`, `/estop-release`), estop status in hardware status output, and execution blocking when latched.
- Added CLI and engine test coverage for emergency stop command toggling and blocked action execution.
- Added execution guardrails for action cooldown and duplicate sequence suppression, including audit fields and structured guard events.
- Added execution-guard unit tests and engine tests for cooldown blocking plus guard refusal logging events.
- Added provider fallback chain support with ordered failover, timeout config, and provider metadata tagging in response raw payload.
- Added provider fallback tests plus bootstrap/config test updates for fallback-enabled defaults and disabled-fallback mode.
- Added provider health probing utility, provider-specific healthcheck hooks, and provider health display in `/hardware-status`.
- Added health snapshot unit tests and CLI hardware-status format tests for single and fallback provider modes.
- Added classifier confidence parsing and low-confidence action clarification gate (`REQUEST_CLARIFICATION_LOW_CONFIDENCE`) before command generation.
- Added classifier confidence parsing tests and engine tests confirming low-confidence action requests force clarification without execution.
- Added explicit ambiguity detection and `REQUEST_CLARIFICATION_AMBIGUOUS` branch before command generation/execution.
- Added ambiguity detector unit tests and engine tests for mixed ambiguous clarification behavior.
- Added `CapabilityRegistry` with default `COMMAND_LIST` capability and routed command-generation validation through registered capabilities.
- Added capability registry tests and command-generation coverage for unknown capability id failure.
- Added command schema version support (`schema_version`), defaulted missing payloads to V1 (`1.0`), and reject-unsupported-version checks.
- Added schema version tests for default V1 assignment, accepted `1.0`, and rejection of unsupported versions.
- Added `ExecutionPlan` builder/split, stored execution plan in audit payload, and introduced `execute_plan` support with backward-compatible executor fallback.
- Added plan-builder tests, non-mutation checks, and engine assertions for persisted execution plan metadata.
- Added `RobotProfile` abstraction and profile lookup, wired profile selection in bootstrap/config, and applied profile-derived safety limits in engine checks.
- Added profile lookup/config tests, CLI status profile assertion, and engine test proving profile-specific safety constraints affect execution decisions.
- Added `ToolCallRecord` model and persisted step-level tool call entries in decision records (classifier, generation, validator, policy, guard, executor/smalltalk).
- Added engine audit assertions verifying persisted tool-call traces for smalltalk and action execution paths.
- Added `DecisionReplayService` for JSONL turn lookup, revalidation, and forced dry-run replay execution.
- Added `/replay <turn_id>` CLI command with replay service wiring and replay execution summary output.
- Added replay service tests (not-found, valid replay dry-run, invalid payload skip) and CLI replay command tests.
- Added `/trace on|off` and `/trace-last` commands with per-turn trace snapshots in CLI.
- Added CLI trace tests for usage validation, toggle behavior, no-trace state, and `/trace-last` rendering.
- Added prompt lint tool module with parse checks, duplicate-id checks, required prompt IDs, and required marker validation.
- Added prompt lint test coverage and `make verify` target (prompt lint + compile + pytest hooks) with contract test.
- Added golden eval fixtures for intent classification and command generation under `evals/fixtures`.
- Added deterministic eval runner module executing intent/command golden fixtures and producing pass/fail summary output.
- Added eval runner tests for fixture loading and pass/fail aggregation.
- Updated README and architecture docs for safety layers, replay/trace commands, prompt lint, capability registry, and golden eval workflows.
- Updated README/architecture contract tests to assert new commands, modules, and diagram references.
- Added global `prompts/system_base.md` and composed it into classifier/command/smalltalk system prompts while recording prompt refs in audit entries.
- Added tests for composed base-prompt usage in classifier/command services, prompt-ref audit capture of `system_base`, and default/lint prompt contracts.
- Updated README and architecture docs to describe global `system_base` prompt layering and traceability.
- Added command-output normalization before validation to map free-form aliases (e.g., forward/ahead/run/go) into strict schema-compatible commands with safe defaults.
- Added tests covering alias normalization (`FORWARD`, `AHEAD`, `GO`, `RUN`) and engine execution path for normalized forward movement.
- Updated command-generation prompt and README examples to document free-form movement phrases and normalization behavior.
- Updated local fallback provider parsing so `MOVE FORWARD`, `move ahead`, `go forward`, and `run` map to `MOVE` with safe default distance (`30cm`) when distance is omitted.
- Added local-provider and engine regression tests for free-form movement without explicit distance.
- Added per-attempt command-generation debug trace (`raw_response_text`, validity, and validation errors) to decision `tool_calls` for `command_generation`.
- Added refusal log enrichment (`commands_refused`) with generation attempt traces for easier debugging.
- Added normalization support for `commands[].type` as alias to `commands[].cmd`, fixing LLM outputs that emit `"type": "MOVE"`/`"type": "TURN"` inside command objects.
- Added command-generation and engine regression coverage for mixed `type`-key command outputs.
- Strengthened `prompts/command_generation.md` contract with explicit `commands[].cmd` examples and invalid `commands[].type` warning.
- Strengthened `prompts/fix_invalid_json.md` to explicitly require `commands[].cmd` keys.
- Added prompt contract tests for `cmd`-only command object guidance.
- Final verification snapshot:
  - `python3 -m compileall -q src tests` (passed)
  - `PYTHONPYCACHEPREFIX=/tmp/pycache python3.14 -m compileall -q src tests` (passed)
  - `PYTHONPATH=src python3.14 -m robot_brain.prompt_lint` (passed)
  - `PYTHONPATH=src python3.14 -m robot_brain.cli` with `MOVE FORWARD` then `/quit` (passed; produced valid `MOVE` command)
  - `PYTHONPATH=src python3.14 -m robot_brain.cli` with `can you step forward please?` then `/quit` (passed; produced valid `MOVE` command)
  - `PYTHONPATH=src python3.14 -m robot_brain.cli` with `can you please but please move forward and then turn left` then `/quit` (passed; produced valid `MOVE` command)
  - `PYTHONPATH=src python3 -m robot_brain.prompt_lint` (passed)
  - `PYTHONPATH=src python3 -m robot_brain.eval_runner` (passed, `total=7 passed=7 failed=0`)
  - `python3 -m pytest -q` (failed: pytest missing)

## Known Issues / Open Questions
- `pytest` is not installed in this environment and cannot be downloaded due network/DNS restrictions.
- `PyYAML` is not installed; `tasks.yaml` is currently maintained directly as text.
- Freenove Tank hardware specifics (exact GPIO/PWM mapping per board revision) still need to be captured before real hardware executor work.

## Run Commands
- Create virtual env: `python3 -m venv .venv`
- Activate: `. .venv/bin/activate`
- Run tests (when pytest is available): `python -m pytest -q`
- Prompt lint: `PYTHONPATH=src python3 -m robot_brain.prompt_lint`
- Run evals: `PYTHONPATH=src python3 -m robot_brain.eval_runner`
- Full verify (when pytest is available): `make verify`
- Syntax check: `python3 -m compileall -q src tests`
- Run CLI without install: `PYTHONPATH=src python3 -m robot_brain.cli`
- Run CLI with explicit Ollama model override:
  - `OLLAMA_MODEL=llama3.1:8b PYTHONPATH=src python3 -m robot_brain.cli`
- Run CLI (once wired): `python -m robot_brain.cli`

## Failure Snapshot
- What failed:
  - `pytest -q` -> `zsh:1: command not found: pytest`
  - `python3 -m pytest -q` -> `No module named pytest`
  - `python3 -m venv .venv && ... pip install pytest` -> package index unreachable
  - `python3 - <<'PY' import yaml ...` -> `No module named 'yaml'`
  - `python3 -m robot_brain.cli` -> `ModuleNotFoundError: No module named 'robot_brain'` when package not installed/PYTHONPATH unset
  - `python3 -m pytest -q` -> `/opt/homebrew/opt/python@3.14/bin/python3.14: No module named pytest`
  - `PYTHONPATH=src python3 -m robot_brain.prompt_lint` initially failed with import error:
    - `ImportError: cannot import name 'parse_prompt_template' from 'robot_brain.prompt_loader'`
  - `git commit -m "Persist raw command-generation attempts for validation debugging"` briefly failed with stale lock:
    - `fatal: Unable to create '.git/index.lock': File exists.`
  - `ps -ax | rg "[g]it"` in sandbox:
    - `zsh:1: operation not permitted: ps`
- Exact error output:
  - `ERROR: Could not find a version that satisfies the requirement pytest (from versions: none)`
  - `ERROR: No matching distribution found for pytest`
  - `ModuleNotFoundError: No module named 'yaml'`
  - `ModuleNotFoundError: No module named 'robot_brain'`
  - `/opt/homebrew/opt/python@3.14/bin/python3.14: No module named pytest`
  - `ImportError: cannot import name 'parse_prompt_template' from 'robot_brain.prompt_loader'`
  - `fatal: Unable to create '/Users/vvagner/WORK/my_prj/robot_tank/.git/index.lock': File exists.`
  - `zsh:1: operation not permitted: ps`
- Suspected causes:
  - Environment has no preinstalled `pytest`/`PyYAML`.
  - Outbound network access to package index is unavailable.
  - Running module directly requires install (`pip install -e .`) or `PYTHONPATH=src`.
  - Prompt lint module referenced a renamed loader function (fixed in `T0100` by using `load_prompt_file`).
  - A short-lived stale git lock file from prior git operation.
  - Sandbox restrictions prevent using `ps` for process inspection.
- Immediate next debugging steps (tiny):
  - Install `pytest` in an online environment and run `make verify`.
  - Confirm Freenove board-revision GPIO mapping before real hardware executor implementation.
  - Retry `git commit` after lock clears.
