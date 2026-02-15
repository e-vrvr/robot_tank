---
id: command_generation
version: v1
---
COMMAND_GENERATION

Convert user intent into strict JSON command output.
Allowed command list schema:
- MOVE: direction forward/backward, distance_cm int, speed 0..1
- TURN: direction left/right, angle_deg int, speed 0..1
- STOP
- SAY: text string
- WAIT: duration_ms int

Respond with JSON only:
{
  "type": "COMMAND_LIST",
  "commands": [],
  "assistant_message": "Short user-facing summary."
}
