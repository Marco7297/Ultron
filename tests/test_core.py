import tempfile
import unittest
from pathlib import Path

from ultron.core import (
    check_python_syntax,
    findings_report,
    iter_source_files,
    scan_security,
)


class CoreTests(unittest.TestCase):
    def test_scans_hardcoded_secret(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "config.py"
            value = "abcdefgh" + "12345678"
            path.write_text('api_key = "' + value + '"\n', encoding="utf-8")
            findings = scan_security([path])
            self.assertEqual(len(findings), 1)
            self.assertEqual(findings[0].rule, "hardcoded-secret")

    def test_clean_file_has_no_findings(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "app.py"
            path.write_text("def add(a, b):\n    return a + b\n", encoding="utf-8")
            findings = scan_security([path])
            self.assertEqual(findings, [])
            self.assertIn("No security", findings_report(findings))

    def test_source_filter_skips_virtual_environment(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "main.py").write_text("print('ok')", encoding="utf-8")
            (root / ".venv").mkdir()
            (root / ".venv" / "ignored.py").write_text("print('no')", encoding="utf-8")
            paths = list(iter_source_files(root))
            self.assertEqual([path.name for path in paths], ["main.py"])

    def test_syntax_check_reports_invalid_python_without_executing(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "broken.py"
            path.write_text("def unfinished(:\n    raise RuntimeError()\n", encoding="utf-8")
            issues = check_python_syntax([path])
            self.assertEqual(len(issues), 1)
            self.assertEqual(issues[0].line, 1)

    def test_syntax_check_accepts_valid_python(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "valid.py"
            path.write_text("value = 1 + 2\n", encoding="utf-8")
            self.assertEqual(check_python_syntax([path]), [])


if __name__ == "__main__":
    unittest.main()
