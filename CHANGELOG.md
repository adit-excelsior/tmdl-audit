# Changelog

All notable changes to `tmdl-audit` will be documented in this file.

## [0.2.0] - 2026-12-16
### Added
- 3 new modeling rules: `MANY_TO_MANY_RELATIONSHIP`, `KEY_COLUMN_SUMMARIZED`, and `INACTIVE_RELATIONSHIP`.
- SARIF 2.1.0 output (`--format sarif`) for native GitHub Code Scanning integration.
- Rule suppression via `--ignore RULE1,RULE2` and `--version` CLI flag.
- `pyproject.toml` packaging (`pip install .`), `unittest` test suite, and GitHub Actions CI matrix (Python 3.10–3.12).

## [0.1.0] - 2026-12-15
### Added
- Initial release with 7 built-in TMDL/DAX rules and Markdown measure dictionary export (`--docs`).
