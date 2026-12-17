# Contributing to tmdl-audit

Contributions, new Power BI Best Practice Analyzer rules, and TMDL parsing edge-case fixes are welcome.

## Running Tests Locally

```bash
python -m unittest discover -s tests -v
```

## Proposing a New Rule

1. Open an issue describing the TMDL pattern, why it matters for performance or maintainability, and a minimal `.tmdl` snippet.
2. Add the rule check to `tmdl_audit.py` and register its metadata in `RULE_METADATA`.
3. Add a unit test in `tests/test_tmdl_audit.py` and open a pull request.
