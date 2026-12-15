# tmdl-audit

A fast, zero-dependency Python CLI tool that audits **Power BI TMDL (`.pbip`) semantic models** for common DAX and data-modeling anti-patterns, and auto-generates a Markdown measure dictionary.

Built for CI/CD pipelines (GitHub Actions, Azure DevOps) where Windows-only GUI tools cannot run.

## Features

- **Zero dependencies:** Pure Python 3 standard library.
- **CI/CD ready:** JSON output (`--format json`) and non-zero exit codes (`--fail-on-error`).
- **Auto-documentation:** Exports all measures, descriptions, and DAX expressions to Markdown (`--docs`).

## Built-in Rules

| Rule ID | Severity | Description |
| :--- | :--- | :--- |
| `BIDIRECTIONAL_RELATIONSHIP` | Error | Flags bi-directional cross-filtering relationships |
| `FILTER_FULL_TABLE` | Error | Flags `FILTER(Table, ...)` iterating over full tables |
| `AUTO_DATE_TABLE` | Warning | Flags hidden Power BI Auto Date/Time tables |
| `AVOID_IFERROR` | Warning | Flags `IFERROR()` usage in DAX measures |
| `AVOID_FLOAT_DATATYPE` | Warning | Flags floating-point (`double`) columns |
| `MISSING_MEASURE_DESCRIPTION` | Info | Flags measures missing `///` documentation comments |
| `USE_DIVIDE_FUNCTION` | Info | Suggests `DIVIDE()` instead of `/` |

## Quick Start

```bash
# Run against the bundled sample model
python tmdl_audit.py examples/

# Generate Markdown documentation
python tmdl_audit.py examples/ --docs MODEL_DOCS.md

# Enforce errors in CI/CD
python tmdl_audit.py path/to/Model.SemanticModel/definition --fail-on-error
```

## Contributing

Issues, new best-practice rules, and pull requests are welcome. Open an issue to propose a new rule or report a TMDL parsing edge case.

## License

MIT
