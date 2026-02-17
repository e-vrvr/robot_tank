# Golden Evals Fixtures

This folder contains deterministic fixture files used by the eval runner.

- `fixtures/intent_golden.json`
  - input text and expected intent labels.
- `fixtures/command_golden.json`
  - input text and expected command payload shape/content.

Fixtures are provider-agnostic, but initially tuned for the local rule-based provider behavior.
