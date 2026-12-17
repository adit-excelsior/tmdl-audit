import io
import json
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

import tmdl_audit


class TestTmdlAudit(unittest.TestCase):
    def test_sample_model_rules(self):
        root = Path(__file__).resolve().parent.parent / "examples"
        findings = []
        measures = []
        for f in sorted(root.rglob("*.tmdl")):
            txt = f.read_text(encoding="utf-8")
            if "relationship " in txt:
                findings.extend(tmdl_audit.audit_relationships_file(f, root))
            if "table " in txt:
                fl, ml = tmdl_audit.audit_table_file(f, root)
                findings.extend(fl)
                measures.extend(ml)

        ids = {f.rule_id for f in findings}
        for expected in (
            "BIDIRECTIONAL_RELATIONSHIP",
            "MANY_TO_MANY_RELATIONSHIP",
            "INACTIVE_RELATIONSHIP",
            "FILTER_FULL_TABLE",
            "AVOID_IFERROR",
            "AVOID_FLOAT_DATATYPE",
            "KEY_COLUMN_SUMMARIZED",
            "MISSING_MEASURE_DESCRIPTION",
            "USE_DIVIDE_FUNCTION",
        ):
            self.assertIn(expected, ids)
        self.assertEqual(len(measures), 3)

    def test_auto_date_table_rule(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "LocalDateTable_123.tmdl"
            p.write_text("table LocalDateTable_123\n\tcolumn Date\n\t\tdataType: dateTime\n", encoding="utf-8")
            findings, _ = tmdl_audit.audit_table_file(p, Path(tmp))
            self.assertEqual([f.rule_id for f in findings], ["AUTO_DATE_TABLE"])

    def test_cli_ignore_and_sarif(self):
        root = Path(__file__).resolve().parent.parent / "examples"
        buf = io.StringIO()
        with redirect_stdout(buf):
            code = tmdl_audit.main([str(root), "--format", "sarif", "--ignore", "INACTIVE_RELATIONSHIP"])
        self.assertEqual(code, 0)
        sarif = json.loads(buf.getvalue())
        self.assertEqual(sarif["version"], "2.1.0")
        rule_ids = {r["ruleId"] for r in sarif["runs"][0]["results"]}
        self.assertNotIn("INACTIVE_RELATIONSHIP", rule_ids)
        self.assertIn("KEY_COLUMN_SUMMARIZED", rule_ids)

    def test_markdown_docs_generation(self):
        root = Path(__file__).resolve().parent.parent / "examples"
        with tempfile.TemporaryDirectory() as tmp:
            out_md = Path(tmp) / "DOCS.md"
            buf = io.StringIO()
            with redirect_stdout(buf):
                tmdl_audit.main([str(root), "--docs", str(out_md)])
            content = out_md.read_text(encoding="utf-8")
            self.assertIn("Total Revenue", content)
            self.assertIn("High Value Sales", content)


if __name__ == "__main__":
    unittest.main()
