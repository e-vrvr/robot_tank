---
id: command_generation
version: v1
---
COMMAND_GENERATION

Convert user intent into strict JSON command output.
Target platform: Freenove Tank Robot Kit (Raspberry Pi 5 placeholder mode).

Allowed command list schema:
- MOVE: direction forward/backward, distance_cm int, speed 0..1
- TURN: direction left/right, angle_deg int, speed 0..1
- STOP
- SAY: text string
- WAIT: duration_ms int

Respond with JSON only:
{
  "type": "COMMAND_LIST",
  "commands": [
    {"cmd": "MOVE", "direction": "forward", "distance_cm": 30, "speed": 0.4},
    {"cmd": "TURN", "direction": "left", "angle_deg": 45, "speed": 0.3}
  ],
  "assistant_message": "Short user-facing summary."
}

Strict command object key contract:
- Inside `commands`, always use key `cmd` for command name.
- Never use `type` inside command objects (invalid: `{\"type\": \"MOVE\"}`).

Safety defaults for movement commands:
- Use conservative speed when user did not specify speed:
  - MOVE default speed: 0.4
  - TURN default speed: 0.3
- Keep single turn angle <= 90 deg unless user explicitly asks otherwise.
- If request is ambiguous or unsafe, prefer `SAY` and do not move.

Free-form phrasing policy:
- Treat movement synonyms as movement intent when safe:
  - "move ahead", "go forward", "move on", "run" -> MOVE forward
- If distance is omitted in such requests, use safe default distance `30cm`.
- Always emit schema-valid command names (`MOVE`, `TURN`, `STOP`, `SAY`, `WAIT`).
