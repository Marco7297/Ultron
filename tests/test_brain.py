import tempfile
import unittest
from pathlib import Path

from ultron.brain import UltronBrain


class BrainTests(unittest.TestCase):
    def test_selects_security_tools_for_security_goal(self):
        with tempfile.TemporaryDirectory() as directory:
            brain = UltronBrain(directory)
            tools = brain.select_tools("Audit this repository for security risks")
            self.assertIn("repository_status", tools)
            self.assertIn("security_scan", tools)

    def test_selects_diff_tools_for_error_goal(self):
        with tempfile.TemporaryDirectory() as directory:
            brain = UltronBrain(directory)
            tools = brain.select_tools("Fix the failing test error")
            self.assertIn("repository_status", tools)
            self.assertIn("git_diff", tools)
            self.assertIn("code_check", tools)

    def test_think_collects_evidence_without_api_key(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "app.py").write_text("print('ok')\n", encoding="utf-8")
            result = UltronBrain(root).think("Explain this project")
            self.assertTrue(result.plan)
            self.assertIn("tool_results", result.as_dict())
            self.assertTrue(result.conclusion)


if __name__ == "__main__":
    unittest.main()
