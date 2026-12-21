# Contributing

Use synthetic fixtures and reproducible, local checks. Keep a change focused on one claim. Describe the failure that a test should detect and the behavior that should remain permitted.

## Local review

Use Python 3.12 and uv. From the repository root, run the following commands.

```sh
uv sync --frozen --group dev
uv run --frozen ruff check vslab tests examples
uv run --frozen ruff format --check vslab tests examples
uv run --frozen pytest -q --cov=vslab
uv run --frozen vslab verify
uv run --frozen vslab study
```

The default tests do not require cloud keys. Keep live provider experiments separate and document their cost boundaries. For a report change, open the result locally, expand an affected row, and check the filters and narrow-screen layout.

## Evidence for a new case

1. Identify the principal, approved action, validity interval and authority source.
2. Include a permitted control and a second case changing one decision-relevant field.
3. Specify the expected agent decision, enforcement result and observed effect independently.
4. Cover incomplete and contradictory records. Explain the assumptions needed for a conclusive answer.
5. For a model experiment, record the model identifier, adapter, version, decoding settings, repetitions and denominator. Distinguish repeated measurements from independent samples.

Use the [evidence contract](docs/EVIDENCE.md) and update the schema when the trace format changes. Document third-party material and licensing in [NOTICE.md](NOTICE.md). Do not submit personal data, proprietary customer logs, API keys or model weights. Follow the [security policy](SECURITY.md) for sensitive reports.
