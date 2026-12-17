#!/usr/bin/env python3
"""
tmdl-audit: Zero-dependency linter and Markdown documentation generator
for Power BI TMDL (.pbip) semantic models.

Outputs Text, JSON, and SARIF 2.1.0 for CI/CD pipelines.
"""

import argparse
import json
import re
import sys
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any, Dict, List, Optional, Set, Tuple

__version__ = "0.2.0"

RULE_METADATA = {
    "BIDIRECTIONAL_RELATIONSHIP": {
        "name": "BidirectionalRelationship",
        "short": "Bi-directional cross-filtering enabled on relationship",
        "severity": "error",
    },
    "FILTER_FULL_TABLE": {
        "name": "FilterFullTable",
        "short": "FILTER() scans an entire table instead of a column",
        "severity": "error",
    },
    "MANY_TO_MANY_RELATIONSHIP": {
        "name": "ManyToManyRelationship",
        "short": "Many-to-many relationship detected",
        "severity": "warning",
    },
    "AUTO_DATE_TABLE": {
        "name": "AutoDateTable",
        "short": "Hidden Power BI Auto Date/Time table detected",
        "severity": "warning",
    },
    "AVOID_IFERROR": {
        "name": "AvoidIfError",
        "short": "IFERROR() degrades DAX query performance",
        "severity": "warning",
    },
    "AVOID_FLOAT_DATATYPE": {
        "name": "AvoidFloatDataType",
        "short": "Column uses floating-point double dataType",
        "severity": "warning",
    },
    "KEY_COLUMN_SUMMARIZED": {
        "name": "KeyColumnSummarized",
        "short": "Key/ID column should set summarizeBy: none",
        "severity": "warning",
    },
    "INACTIVE_RELATIONSHIP": {
        "name": "InactiveRelationship",
        "short": "Inactive relationship detected in semantic model",
        "severity": "info",
    },
    "MISSING_MEASURE_DESCRIPTION": {
        "name": "MissingMeasureDescription",
        "short": "Measure lacks /// documentation comment",
        "severity": "info",
    },
    "USE_DIVIDE_FUNCTION": {
        "name": "UseDivideFunction",
        "short": "Prefer DIVIDE() over raw '/' operator in DAX",
        "severity": "info",
    },
}


@dataclass
class Finding:
    rule_id: str
    severity: str  # "error" | "warning" | "info"
    file: str
    object_name: str
    message: str


@dataclass
class MeasureDoc:
    table: str
    name: str
    description: str
    expression: str


def strip_quotes(name: str) -> str:
    name = name.strip()
    if len(name) >= 2 and name[0] == "'" and name[-1] == "'":
        return name[1:-1]
    return name


def audit_table_file(path: Path, root: Path) -> Tuple[List[Finding], List[MeasureDoc]]:
    findings: List[Finding] = []
    measures: List[MeasureDoc] = []
    rel_path = str(path.relative_to(root)) if path.is_relative_to(root) else str(path)
    lines = path.read_text(encoding="utf-8", errors="replace").splitlines()

    table_name = path.stem
    for line in lines:
        m = re.match(r"^\s*table\s+(.+)$", line)
        if m:
            table_name = strip_quotes(m.group(1))
            if table_name.startswith(("LocalDateTable_", "DateTableTemplate_")):
                findings.append(
                    Finding(
                        rule_id="AUTO_DATE_TABLE",
                        severity="warning",
                        file=rel_path,
                        object_name=table_name,
                        message="Auto Date/Time table detected. Disable Auto Date/Time and use a dedicated Date table.",
                    )
                )
            break

    i = 0
    pending_doc: List[str] = []
    while i < len(lines):
        line = lines[i]
        stripped = line.strip()

        if stripped.startswith("///"):
            pending_doc.append(stripped[3:].strip())
            i += 1
            continue

        col_match = re.match(r"^\s*column\s+(.+)$", line)
        if col_match:
            col_name = strip_quotes(col_match.group(1))
            col_indent = len(line) - len(line.lstrip())
            summarize_by = None
            data_type = None
            j = i + 1
            while j < len(lines):
                sub = lines[j]
                if sub.strip() and (len(sub) - len(sub.lstrip())) <= col_indent:
                    break
                m_dt = re.match(r"^\s*dataType:\s*(\S+)", sub, re.IGNORECASE)
                if m_dt:
                    data_type = m_dt.group(1).lower()
                m_sum = re.match(r"^\s*summarizeBy:\s*(\S+)", sub, re.IGNORECASE)
                if m_sum:
                    summarize_by = m_sum.group(1).lower()
                j += 1

            if data_type == "double":
                findings.append(
                    Finding(
                        rule_id="AVOID_FLOAT_DATATYPE",
                        severity="warning",
                        file=rel_path,
                        object_name=f"{table_name}[{col_name}]",
                        message="Column uses 'double' (floating-point). Prefer 'decimal' or 'int64' to avoid rounding drift.",
                    )
                )

            if re.search(r"(Key|ID|Id|_id)$", col_name) and summarize_by and summarize_by != "none":
                findings.append(
                    Finding(
                        rule_id="KEY_COLUMN_SUMMARIZED",
                        severity="warning",
                        file=rel_path,
                        object_name=f"{table_name}[{col_name}]",
                        message=f"Key/ID column has summarizeBy '{summarize_by}'. Set 'summarizeBy: none' to avoid accidental aggregation.",
                    )
                )

            pending_doc = []
            i = j
            continue

        meas_match = re.match(r"^(\s*)measure\s+(.+?)\s*=\s*(.*)$", line)
        if meas_match:
            indent = len(meas_match.group(1))
            meas_name = strip_quotes(meas_match.group(2))
            first_expr = meas_match.group(3).strip()
            expr_lines = [first_expr] if first_expr and first_expr != "```" else []
            in_fence = first_expr == "```"

            j = i + 1
            while j < len(lines):
                sub = lines[j]
                sub_stripped = sub.strip()
                if in_fence:
                    if sub_stripped == "```":
                        in_fence = False
                        j += 1
                        continue
                    expr_lines.append(sub_stripped)
                    j += 1
                    continue
                if sub_stripped and (len(sub) - len(sub.lstrip())) <= indent:
                    break
                if re.match(
                    r"^\s*(formatString|lineageTag|displayFolder|isHidden|annotation)\b",
                    sub,
                ):
                    j += 1
                    continue
                if sub_stripped and not sub_stripped.startswith("///"):
                    expr_lines.append(sub_stripped)
                j += 1

            expression = "\n".join(expr_lines).strip()
            description = " ".join(pending_doc).strip()
            full_name = f"{table_name}[{meas_name}]"

            measures.append(
                MeasureDoc(
                    table=table_name,
                    name=meas_name,
                    description=description,
                    expression=expression,
                )
            )

            if not description:
                findings.append(
                    Finding(
                        rule_id="MISSING_MEASURE_DESCRIPTION",
                        severity="info",
                        file=rel_path,
                        object_name=full_name,
                        message="Measure has no /// description comment for documentation.",
                    )
                )

            if re.search(r"\bIFERROR\s*\(", expression, re.IGNORECASE):
                findings.append(
                    Finding(
                        rule_id="AVOID_IFERROR",
                        severity="warning",
                        file=rel_path,
                        object_name=full_name,
                        message="Avoid IFERROR() in DAX; it degrades query performance. Use DIVIDE() or explicit checks.",
                    )
                )

            if re.search(
                r"\bFILTER\s*\(\s*'?[A-Za-z0-9_ ]+'?\s*,", expression, re.IGNORECASE
            ):
                findings.append(
                    Finding(
                        rule_id="FILTER_FULL_TABLE",
                        severity="error",
                        file=rel_path,
                        object_name=full_name,
                        message="FILTER() scans an entire table. Filter specific columns with VALUES() or ALL() instead.",
                    )
                )

            if (
                re.search(r"(?<![/:*])/(?![/*])", expression)
                and "DIVIDE(" not in expression.upper()
            ):
                findings.append(
                    Finding(
                        rule_id="USE_DIVIDE_FUNCTION",
                        severity="info",
                        file=rel_path,
                        object_name=full_name,
                        message="Found '/' operator. Consider using DIVIDE() to safely handle divide-by-zero.",
                    )
                )

            pending_doc = []
            i = j
            continue

        if stripped and not stripped.startswith("///"):
            pending_doc = []
        i += 1

    return findings, measures


def audit_relationships_file(path: Path, root: Path) -> List[Finding]:
    findings: List[Finding] = []
    rel_path = str(path.relative_to(root)) if path.is_relative_to(root) else str(path)
    lines = path.read_text(encoding="utf-8", errors="replace").splitlines()

    current_rel = None
    from_col = ""
    to_col = ""
    is_bidi = False
    is_inactive = False
    from_card = ""
    to_card = ""

    def flush() -> None:
        if not current_rel:
            return
        label = f"{from_col} <-> {to_col}" if from_col and to_col else current_rel
        if is_bidi:
            findings.append(
                Finding(
                    rule_id="BIDIRECTIONAL_RELATIONSHIP",
                    severity="error",
                    file=rel_path,
                    object_name=label,
                    message="Bi-directional cross-filtering enabled. Avoid unless strictly required to prevent ambiguity and slow queries.",
                )
            )
        if from_card == "many" and to_card == "many":
            findings.append(
                Finding(
                    rule_id="MANY_TO_MANY_RELATIONSHIP",
                    severity="warning",
                    file=rel_path,
                    object_name=label,
                    message="Many-to-many relationship detected. Consider introducing a bridge/dimension table for predictable filtering.",
                )
            )
        if is_inactive:
            findings.append(
                Finding(
                    rule_id="INACTIVE_RELATIONSHIP",
                    severity="info",
                    file=rel_path,
                    object_name=label,
                    message="Inactive relationship detected. Verify it is referenced via USERELATIONSHIP() or remove it.",
                )
            )

    for line in lines:
        rel_match = re.match(r"^\s*relationship\s+(.+)$", line)
        if rel_match:
            flush()
            current_rel = rel_match.group(1).strip()
            from_col = ""
            to_col = ""
            is_bidi = False
            is_inactive = False
            from_card = ""
            to_card = ""
            continue
        if current_rel:
            m_from = re.match(r"^\s*fromColumn:\s*(.+)$", line)
            m_to = re.match(r"^\s*toColumn:\s*(.+)$", line)
            m_fc = re.match(r"^\s*fromCardinality:\s*(\S+)", line, re.IGNORECASE)
            m_tc = re.match(r"^\s*toCardinality:\s*(\S+)", line, re.IGNORECASE)
            if m_from:
                from_col = m_from.group(1).strip()
            elif m_to:
                to_col = m_to.group(1).strip()
            elif m_fc:
                from_card = m_fc.group(1).lower()
            elif m_tc:
                to_card = m_tc.group(1).lower()
            elif re.match(
                r"^\s*crossFilteringBehavior:\s*bothDirections\b", line, re.IGNORECASE
            ):
                is_bidi = True
            elif re.match(r"^\s*isActive:\s*false\b", line, re.IGNORECASE):
                is_inactive = True
    flush()
    return findings


def write_markdown_docs(measures: List[MeasureDoc], output_path: Path) -> None:
    lines = ["# Semantic Model Measure Dictionary\n"]
    if not measures:
        lines.append("_No measures found._\n")
    else:
        lines.append("| Table | Measure | Description | DAX |")
        lines.append("| :--- | :--- | :--- | :--- |")
        for m in sorted(measures, key=lambda x: (x.table, x.name)):
            desc = m.description or "_Missing_"
            expr = " ".join(m.expression.splitlines()).replace("|", "\\|")
            lines.append(f"| {m.table} | `{m.name}` | {desc} | `{expr}` |")
    output_path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def to_sarif(findings: List[Finding]) -> Dict[str, Any]:
    rules = []
    for rule_id, meta in RULE_METADATA.items():
        level = "note" if meta["severity"] == "info" else meta["severity"]
        rules.append(
            {
                "id": rule_id,
                "name": meta["name"],
                "shortDescription": {"text": meta["short"]},
                "defaultConfiguration": {"level": level},
            }
        )

    results = []
    for f in findings:
        level = "note" if f.severity == "info" else f.severity
        results.append(
            {
                "ruleId": f.rule_id,
                "level": level,
                "message": {"text": f"[{f.object_name}] {f.message}"},
                "locations": [
                    {
                        "physicalLocation": {
                            "artifactLocation": {"uri": f.file.replace("\\", "/")}
                        }
                    }
                ],
            }
        )

    return {
        "$schema": "https://json.schemastore.org/sarif-2.1.0.json",
        "version": "2.1.0",
        "runs": [
            {
                "tool": {
                    "driver": {
                        "name": "tmdl-audit",
                        "version": __version__,
                        "informationUri": "https://github.com/adit-excelsior/tmdl-audit",
                        "rules": rules,
                    }
                },
                "results": results,
            }
        ],
    }


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(
        prog="tmdl-audit",
        description="Audit Power BI TMDL semantic models and generate measure documentation.",
    )
    parser.add_argument("path", help="Path to a TMDL definition folder or .tmdl file")
    parser.add_argument(
        "--format",
        choices=["text", "json", "sarif"],
        default="text",
        help="Output format (default: text)",
    )
    parser.add_argument(
        "--docs",
        metavar="FILE",
        help="Generate a Markdown measure dictionary at the specified file path",
    )
    parser.add_argument(
        "--ignore",
        default="",
        help="Comma-separated list of rule IDs to suppress (e.g. MISSING_MEASURE_DESCRIPTION,USE_DIVIDE_FUNCTION)",
    )
    parser.add_argument(
        "--fail-on-error",
        action="store_true",
        help="Exit with code 1 if any 'error' severity findings exist (useful for CI/CD)",
    )
    parser.add_argument(
        "--version",
        action="version",
        version=f"%(prog)s {__version__}",
    )
    args = parser.parse_args(argv)

    target = Path(args.path).resolve()
    if not target.exists():
        print(f"Error: path not found: {target}", file=sys.stderr)
        return 2

    ignored: Set[str] = {r.strip().upper() for r in args.ignore.split(",") if r.strip()}
    files = [target] if target.is_file() else sorted(target.rglob("*.tmdl"))
    root = target.parent if target.is_file() else target

    all_findings: List[Finding] = []
    all_measures: List[MeasureDoc] = []

    for f in files:
        content = f.read_text(encoding="utf-8", errors="replace")
        if re.search(r"^\s*relationship\s+", content, re.MULTILINE):
            all_findings.extend(audit_relationships_file(f, root))
        if re.search(r"^\s*table\s+", content, re.MULTILINE):
            f_list, m_list = audit_table_file(f, root)
            all_findings.extend(f_list)
            all_measures.extend(m_list)

    all_findings = [f for f in all_findings if f.rule_id.upper() not in ignored]

    if args.docs:
        write_markdown_docs(all_measures, Path(args.docs))

    if args.format == "json":
        print(json.dumps([asdict(f) for f in all_findings], indent=2))
    elif args.format == "sarif":
        print(json.dumps(to_sarif(all_findings), indent=2))
    else:
        if not all_findings:
            print("PASS: No TMDL issues found.")
        else:
            for item in all_findings:
                print(
                    f"[{item.severity.upper()}] {item.rule_id} | {item.object_name} ({item.file})\n"
                    f"  -> {item.message}"
                )
            counts = {
                s: sum(1 for x in all_findings if x.severity == s)
                for s in ("error", "warning", "info")
            }
            print(
                f"\nSummary: {counts['error']} error(s), "
                f"{counts['warning']} warning(s), {counts['info']} info."
            )

    if args.fail_on_error and any(f.severity == "error" for f in all_findings):
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
