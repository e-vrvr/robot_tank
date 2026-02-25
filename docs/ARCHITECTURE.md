# Robot Brain Architecture

## Purpose
This document explains how the MVP is organized for local development today and extension to Raspberry Pi robot control later.
For Freenove Tank placeholder details, see `docs/FREENOVE_PLACEHOLDER.md`.

## Design Principles
- Interface-first modules for easy component swapping.
- Local-first execution with cloud provider as optional adapter.
- Strict validation before any command execution.
- Auditable decisions for every user turn.
- Prompts editable outside code and reloadable at runtime.

## Component Diagram

```mermaid
flowchart LR
    subgraph UI
      CLI[RobotBrainCLI]
      IN[TextInputAdapter]
      OUT[TextOutputAdapter]
    end

    subgraph Core
      ENG[RobotBrainEngine]
      MEM[RollingMemoryStore]
      CLS[IntentClassifierService]
      CMD[CommandGenerationService]
      SMT[SmalltalkService]
      SCH[CommandSchemaValidator]
      CAP[CapabilityRegistry]
      POL[SafetyPolicy]
      GRD[ExecutionGuard]
      CLF[ClarificationGate]
      RPL[ReplayService]
    end

    subgraph Providers
      OLL[OllamaProvider]
      LRP[LocalRuleBasedProvider]
      OAI[OpenAICompatibleProvider]
    end

    subgraph Execution
      EX[MockExecutor]
    end

    subgraph Audit
      JLOG[JsonlAuditSink]
      SQL[SQLiteAuditSink]
      SLOG[StructuredLogger]
    end

    IN --> CLI
    CLI --> ENG
    ENG --> MEM
    ENG --> CLS
    ENG --> CMD
    ENG --> SMT
    CMD --> SCH
    CMD --> CAP
    ENG --> CLF
    ENG --> POL
    ENG --> GRD
    CLI --> RPL
    CLS --> OLL
    CMD --> OLL
    SMT --> OLL
    CLS --> LRP
    CMD --> LRP
    SMT --> LRP
    CLS --> OAI
    CMD --> OAI
    SMT --> OAI
    ENG --> EX
    ENG --> JLOG
    ENG --> SQL
    ENG --> SLOG
    ENG --> OUT
```

## Package Responsibilities
- `src/robot_brain/cli.py`
  - Terminal loop.
  - Slash command handling: `/help`, `/reload-prompts`, `/quit`.
  - Session + turn IDs.
- `src/robot_brain/engine.py`
  - Orchestrates one turn end-to-end.
  - Decision path: classify -> generate/validate -> execute or refuse -> audit.
- `src/robot_brain/services/*`
  - `classifier.py`: intent classification parsing.
  - `command_generation.py`: strict JSON generation + retry on invalid output.
  - `smalltalk.py`: smalltalk response generation.
- `src/robot_brain/command_schema.py`
  - Strict schema checks with explicit rejection of unknown fields.
- `src/robot_brain/capability_registry.py`
  - Pluggable capability registration and validation dispatch.
- `src/robot_brain/safety_policy.py`
  - Profile-driven safety checks after schema validation.
- `src/robot_brain/execution_guard.py`
  - Cooldown and duplicate suppression guards.
- `src/robot_brain/replay.py`
  - JSONL decision lookup and dry-run replay execution.
- `src/robot_brain/eval_runner.py`
  - Golden fixture eval runner for deterministic regressions.
- `src/robot_brain/prompt_lint.py`
  - Prompt contract/lint checks used by `make verify`.
- `src/robot_brain/prompt_loader.py` and `src/robot_brain/prompt_registry.py`
  - Prompt parsing (`id`, `version`, body) + SHA-256.
  - Reload support.
- `src/robot_brain/prompt_compose.py`
  - Layered system-prompt composition (`system_base` + task prompt).
- `src/robot_brain/providers/*`
  - `OllamaProvider` for local model inference via `http://localhost:11434/api/chat`.
  - Local deterministic provider fallback for offline/test usage.
  - OpenAI-compatible adapter for swappable remote/local API servers.
- `src/robot_brain/executors/mock.py`
  - Dry-run/simulated command execution.
- `src/robot_brain/audit.py`
  - Decision record model.
  - JSONL and SQLite audit sinks.
- `src/robot_brain/config.py`
  - Runtime settings from `config/runtime.toml`, `.env`, and process env.
  - Default provider kind is Ollama.
- `src/robot_brain/structured_logging.py`
  - Structured logs with correlation IDs.

## Turn Lifecycle
1. Read user input from CLI adapter.
2. Handle slash command early if present.
3. Build turn context (`session_id`, `turn_id`).
4. Classify intent via classifier service.
4a. Compose system prompt from `system_base` + task prompt for each LLM call.
5. If intent is `UNSUPPORTED`: refuse with explanation, skip generation/execution, and write refusal audit record.
6. If action/mixed: generate strict JSON command list.
6a. Action generation uses delta context by default (no prior-turn replay unless user explicitly asks to repeat/continue previous commands).
7. Validate command list schema.
8. Retry once using fix prompt when invalid.
9. Execute validated commands with executor (dry-run default ON).
10. Persist decision record to audit sinks.
11. Print assistant message and action summary.
12. Optional replay/trace workflows can inspect and re-run prior turn decisions.

## Extension Points
- Voice input/output:
  - Add `VoiceInputAdapter` and `SpeechOutputAdapter`.
- Real robot control:
  - Add `RobotExecutor` implementing `CommandExecutor`.
- Memory expansion:
  - Replace rolling window with long-term memory implementation.
- LLM provider:
  - Add local model provider implementing `LLMProvider`.

## Safety Constraints
- Never execute unvalidated commands.
- Unknown command fields are rejected.
- Requests outside schema are classified `UNSUPPORTED`, refused with explanation, and never executed.
- Dry-run default prevents accidental actuation during development.
- Structured logs include refusal events (`unsupported_intent_refused`) for traceability.
- Emergency stop latch blocks all action execution until explicitly released.
- Cooldown and dedup guards suppress unsafe rapid/repeated action loops.
