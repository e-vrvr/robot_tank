# Freenove Tank Placeholder Architecture (Raspberry Pi 5)

## Scope
This phase defines placeholder-only control for the Freenove Tank Robot Kit.  
No GPIO or motor hardware writes occur yet. The system only maps validated commands into planned low-level operations and logs each step for debugging.

## Target Hardware (Later Real Executor)
- Platform: Raspberry Pi 5
- Robot kit: Freenove Tank Robot Kit for Raspberry Pi
- Current mode: simulation placeholders only

## End-to-End Flow
1. Input arrives from text interface (voice adapter later).
2. Raw input is logged (`incoming_input_received`).
3. Wake phrase parser checks for `hey <robot_name>, ...` (to be added in `T0058`).
4. Intent classification runs (smalltalk/action/mixed).
5. Action requests produce strict JSON command list through LLM.
6. JSON is validated against command schema.
7. Placeholder mapper converts commands to Freenove operation intents.
8. Placeholder executor logs intended GPIO/PWM operations.
9. Decision record persists prompt refs, validation, and execution summary.

## Logging Checkpoints (Debug-First)
- `incoming_input_received`: raw text as entered.
- `wake_phrase_processed`: detected name, stripped command text, match result.
- `intent_classified`: classification output and reasoning summary.
- `command_json_generated`: raw LLM JSON response.
- `command_json_validated`: valid/invalid and errors.
- `freenove_mapping_built`: command-to-operation mapping summary.
- `freenove_placeholder_executed`: planned motor/servo operations and dry-run status.
- `decision_record_written`: durable audit write confirmation.

## Placeholder Operation Model
Planned operation types to represent Freenove behavior:
- `LEFT_MOTOR_PWM`
- `RIGHT_MOTOR_PWM`
- `MOTOR_DIRECTION`
- `SERVO_ANGLE`
- `PAUSE_MS`
- `SAY_TEXT`

These operations are logs-only in placeholder mode.

## Safety Boundaries
- Never execute unvalidated JSON commands.
- Reject unknown command fields or unsupported command types.
- Clamp/validate speed, angle, and distance before mapping.
- Keep dry-run mode enabled by default.
- If mapping fails, execute nothing and return safe refusal message.

## Robot Name (Teachable)
Planned behavior:
- User can set robot name via CLI command (`/set-robot-name <name>`).
- User can inspect current robot name (`/robot-name`).
- Wake phrase parser uses stored name for detection.
- Name changes are audited as configuration events.

## Local Laptop Placeholder Runbook
1. Start Ollama:
   - `ollama serve`
2. Pull model (if not present):
   - `ollama pull qwen2.5:7b`
3. Ensure Freenove placeholder mode is enabled in `.env` or shell:
   - `RB_FREENOVE_ENABLED=true`
   - `RB_FREENOVE_PIN_PROFILE=freenove_tank_default`
4. Start app:
   - `PYTHONPATH=src python3 -m robot_brain.cli`
5. Verify active executor:
   - run `/hardware-status`
   - expected executor: `FreenovePlaceholderExecutor`

## Raspberry Pi 5 Placeholder Runbook
1. Install Python 3.11+ and clone repo on Pi.
2. Create venv and install project dependencies.
3. Install Ollama for Raspberry Pi and pull an efficient model:
   - `ollama pull qwen2.5:7b` or `ollama pull llama3.1:8b`
4. Configure runtime for placeholder mode:
   - `RB_PROVIDER_KIND=ollama`
   - `RB_FREENOVE_ENABLED=true`
   - `RB_FREENOVE_PIN_PROFILE=pi5_freenove_tank`
   - keep dry-run enabled during placeholder phase.
5. Run CLI and test safe flow:
   - input: `move 15 centimeters ahead and turn right 90 degrees`
   - confirm command validation and placeholder execution logs.

## Verification Checklist
- `/hardware-status` returns Freenove placeholder executor.
- Action request produces strict `COMMAND_LIST` JSON.
- Validation passes before execution.
- Decision record contains:
  - `hardware_target`
  - `mapped_action_summary`
  - validation and execution outcomes.
