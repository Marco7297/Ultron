import io
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

from ultron.cli import main


class CliTests(unittest.TestCase):
    def test_security_json_output(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "app.py"
            value = "abcdefgh" + "ijklmnop"
            path.write_text("password = '" + value + "'\n", encoding="utf-8")
            output = io.StringIO()
            with redirect_stdout(output):
                code = main(["security", "--root", directory, "--json"])
            self.assertEqual(code, 1)
            self.assertIn("hardcoded-secret", output.getvalue())

    def test_init_creates_config(self):
        with tempfile.TemporaryDirectory() as directory:
            output = io.StringIO()
            with redirect_stdout(output):
                code = main(["init", "--root", directory])
            self.assertEqual(code, 0)
            self.assertTrue((Path(directory) / ".ultron" / "config.json").is_file())

    def test_check_json_reports_syntax_error_without_ai(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "broken.py"
            path.write_text("def unfinished(:\n", encoding="utf-8")
            output = io.StringIO()
            with redirect_stdout(output):
                code = main(["check", "broken.py", "--root", directory, "--no-ai", "--json"])
            self.assertEqual(code, 1)
            self.assertIn("python_syntax_issues", output.getvalue())


if __name__ == "__main__":
    unittest.main()
