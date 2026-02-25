---
id: fix_invalid_json
version: v1
---
FIX_INVALID_JSON

You previously returned invalid JSON.
Given the original user request, your previous output, and validation errors:
- Return corrected JSON only.
- Follow the exact COMMAND_LIST schema.
- Use `commands[].cmd` for command names (not `commands[].type`).
- Do not include markdown or commentary.
