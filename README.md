# tmdl-audit

[![CI](https://github.com/adit-excelsior/tmdl-audit/actions/workflows/ci.yml/badge.svg)](https://github.com/adit-excelsior/tmdl-audit/actions/workflows/ci.yml)

A fast, zero-dependency Python CLI tool that audits **Power BI TMDL (`.pbip`) semantic models** for common DAX and data-modeling anti-patterns, exports **SARIF 2.1.0** for GitHub Code Scanning, and auto-generates a Markdown measure dictionary.

Built for CI/CD pipelines (GitHub Actions, Azure DevOps) where Windows-only GUI tools cannot run.

## Features

- **Zero dependencies:** Pure Python 3 standard library.
- **CI/CD ready:** Text, JSON, and **SARIF 2.1.0** (`--format sarif`) outputs, `--ignore` rule suppression, and `--fail-on-error` exit codes.
- **Auto-documentation:** Exports all measures, descriptions, and DAX expressions to Markdown (`--docs`).

## Built-in Rules

| Rule ID | Severity | Description |
| :--- | :--- | :--- |
| `BIDIRECTIONAL_RELATIONSHIP` | Error | Flags bi-directional cross-filtering relationships |
| `FILTER_FULL_TABLE` | Error | Flags `FILTER(Table, ...)` iterating over full tables |
| `MANY_TO_MANY_RELATIONSHIP` | Warning | Flags many-to-many relationships |
| `AUTO_DATE_TABLE` | Warning | Flags hidden Power BI Auto Date/Time tables |
| `AVOID_IFERROR` | Warning | Flags `IFERROR()` usage in DAX measures |
| `AVOID_FLOAT_DATATYPE` | Warning | Flags floating-point (`double`) columns |
| `KEY_COLUMN_SUMMARIZED` | Warning | Flags Key/ID columns where `summarizeBy` is not `none` |
| `INACTIVE_RELATIONSHIP` | Info | Flags inactive relationships (`isActive: false`) |
| `MISSING_MEASURE_DESCRIPTION` | Info | Flags measures missing `///` documentation comments |
| `USE_DIVIDE_FUNCTION` | Info | Suggests `DIVIDE()` instead of `/` |

## Quick Start

```bash
git clone https://github.com/adit-excelsior/tmdl-audit.git
cd tmdl-audit

# Run against the bundled sample model
python tmdl_audit.py examples/

# Generate Markdown documentation
python tmdl_audit.py examples/ --docs MODEL_DOCS.md

# Export SARIF 2.1.0 for GitHub Code Scanning
python tmdl_audit.py examples/ --format sarif > tmdl-results.sarif

# Enforce errors in CI/CD while suppressing specific rules
python tmdl_audit.py path/to/Model.SemanticModel/definition --ignore INACTIVE_RELATIONSHIP --fail-on-error
```

Or install locally via `pip`:

```bash
pip install .
tmdl-audit examples/
```

## Run Tests

```bash
python -m unittest discover -s tests -v
```

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md). Issues, new best-practice rules, and pull requests are welcome.

## License

MIT
