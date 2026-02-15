---
id: intent_classification
version: v1
---
INTENT_CLASSIFICATION

Classify the user input into one of:
- SMALLTALK
- ROBOT_ACTION
- MIXED
- UNSUPPORTED

Return strict JSON only:
{
  "intent": "ROBOT_ACTION",
  "reasoning_summary": "Short operational summary with no chain-of-thought."
}
