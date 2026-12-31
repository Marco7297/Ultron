from __future__ import annotations

import json
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Callable

from .core import (
    diff,
    check_python_syntax,
    findings_report,
    iter_source_files,
    repository_context,
    scan_security,
)
from .provider import complete


@dataclass(frozen=True)
class PlanStep:
    action: str
    reason: str


@dataclass(frozen=True)
class BrainResult:
    goal: str
    reasoning: str
    plan: list[PlanStep]
    tool_results: dict
    conclusion: str

    def as_dict(self) -> dict:
        result = asdict(self)
        result["plan"] = [asdict(step) for step in self.plan]
        return result


class UltronBrain:
    """Bounded, local-first reasoning loop for repository tasks."""

    def __init__(self, root: str | Path = "."):
        self.root = Path(root).resolve()

    def select_tools(self, goal: str) -> list[str]:
        text = goal.lower()
        tools: list[str] = []

        if any(word in text for word in ("error", "bug", "fail", "fix", "debug")):
            tools.extend(("git_diff", "code_check"))
        if any(word in text for word in ("check", "review", "inspect", "solve", "code")):
            tools.append("code_check")
        if any(word in text for word in ("security", "vulnerable", "hacking", "pentest", "risk", "audit")):
            tools.append("security_scan")
        if any(word in text for word in ("plan", "implement", "build", "change", "create")):
            tools.append("repository_context")
        if not tools:
            tools.extend(("repository_context", "security_scan"))
        if "repository_status" not in tools:
            tools.insert(0, "repository_status")
        return list(dict.fromkeys(tools))

    def _repository_status(self) -> dict:
        return repository_context(self.root, max_files=100)

    def _git_diff(self) -> dict:
        change = diff(self.root)
        return {"diff": change[:40_000]}

    def _security_scan(self) -> dict:
        paths = list(iter_source_files(self.root))
        findings = scan_security(paths)
        return {
            "report": findings_report(findings),
            "findings": [finding.as_dict() for finding in findings],
        }

    def _code_check(self) -> dict:
        paths = list(iter_source_files(self.root))
        issues = check_python_syntax(paths)
        return {
            "python_syntax_issues": [issue.as_dict() for issue in issues],
            "checked_python_files": sum(path.suffix.lower() == ".py" for path in paths),
        }

    def _repository_context(self) -> dict:
        return repository_context(self.root, max_files=40)

    def run_tool(self, name: str) -> dict:
        tools: dict[str, Callable[[], dict]] = {
            "repository_status": self._repository_status,
            "repository_context": self._repository_context,
            "git_diff": self._git_diff,
            "security_scan": self._security_scan,
            "code_check": self._code_check,
        }
        return tools[name]()

    def plan(self, goal: str) -> list[PlanStep]:
        tool_names = self.select_tools(goal)
        reasons = {
            "repository_status": "Establish repository cleanliness and available source files.",
            "repository_context": "Read relevant project structure and implementation context.",
            "git_diff": "Inspect current changes to locate regressions or broken code.",
            "security_scan": "Identify common defensive security weaknesses.",
            "code_check": "Parse Python files safely and locate syntax errors before suggesting fixes.",
        }
        return [PlanStep(action=name, reason=reasons[name]) for name in tool_names]

    def think(self, goal: str, *, timeout: int = 60) -> BrainResult:
        plan = self.plan(goal)
        tool_results = {step.action: self.run_tool(step.action) for step in plan}
        reasoning = (
            "I selected tools from the requested goal, then gathered repository evidence "
            "before proposing a solution. I will favor defensive fixes and avoid "
            "inventing requirements that are not present in the repository."
        )

        prompt = (
            "You are Ultron's autonomous reasoning core. Analyze the goal and evidence.\n"
            "Keep the scope limited to defensive coding, debugging, authorized security "
            "review, planning, and implementation guidance. Do not provide destructive "
            "actions or instructions for unauthorized intrusion.\n\n"
            f"GOAL:\n{goal}\n\n"
            f"PLAN:\n{json.dumps([asdict(step) for step in plan], indent=2)}\n\n"
            f"EVIDENCE:\n{json.dumps(tool_results, indent=2)[:80_000]}"
            "\n\nRespond with:\n"
            "1. Root-cause reasoning\n"
            "2. Recommended next actions\n"
            "3. Validation steps\n"
            "4. Risks and uncertainties"
        )

        try:
            conclusion = complete(prompt, timeout=timeout)
        except Exception as exc:
            conclusion = (
                "AI reasoning is unavailable: "
                f"{exc}\n\nLocal evidence was collected successfully. "
                "Review the tool results above and configure ULTRON_API_KEY "
                "to enable synthesis."
            )

        return BrainResult(
            goal=goal,
            reasoning=reasoning,
            plan=plan,
            tool_results=tool_results,
            conclusion=conclusion,
        )
