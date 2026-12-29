from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from .brain import UltronBrain
from .core import (
    check_python_syntax,
    diff,
    findings_report,
    iter_source_files,
    repository_context,
    scan_security,
)
from .provider import ProviderError, complete


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="ultron",
        description="Local AI coding and security agent",
    )
    subcommands = parser.add_subparsers(dest="command", required=True)

    ask = subcommands.add_parser("ask", help="Ask the configured AI about a repository")
    ask.add_argument("question", nargs="+")
    ask.add_argument("--root", default=".", help="Repository root")
    ask.add_argument("--json", action="store_true", help="Print provider response as JSON")

    security = subcommands.add_parser("security", help="Scan source files for security risks")
    security.add_argument("paths", nargs="*", default=None)
    security.add_argument("--root", default=".")
    security.add_argument("--json", action="store_true")

    check = subcommands.add_parser(
        "check",
        help="Check Python syntax and ask the AI for code fixes",
    )
    check.add_argument("paths", nargs="*", default=None)
    check.add_argument("--root", default=".")
    check.add_argument("--no-ai", action="store_true", help="Run local syntax checks only")
    check.add_argument("--json", action="store_true")

    review = subcommands.add_parser("review", help="Review a Git diff with the AI provider")
    review.add_argument("--base", default="HEAD", help="Base for git diff")
    review.add_argument("--root", default=".")

    brain = subcommands.add_parser(
        "brain",
        help="Run Ultron's bounded reasoning loop against a repository",
    )
    brain.add_argument("goal", nargs="+")
    brain.add_argument("--root", default=".")
    brain.add_argument("--json", action="store_true")

    status_command = subcommands.add_parser(
        "status",
        help="Show repository and Ultron status",
    )
    status_command.add_argument("--root", default=".")
    init_command = subcommands.add_parser(
        "init",
        help="Create a local Ultron configuration",
    )
    init_command.add_argument("--root", default=".")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    root = Path(args.root).resolve() if hasattr(args, "root") else Path.cwd()

    if args.command == "init":
        config = root / ".ultron"
        if not config.exists():
            config.mkdir(parents=True)
        config_file = config / "config.json"
        if not config_file.exists():
            config_file.write_text(
                json.dumps(
                    {
                        "model": "gpt-4o-mini",
                        "ignore": [],
                    },
                    indent=2,
                ),
                encoding="utf-8",
            )
        print(f"Initialized Ultron at {config_file}")
        return 0

    if args.command == "status":
        context = repository_context(root, max_files=100)
        print(f"Repository: {root}")
        print(f"Source files: {len(context['files'])}")
        print("Git status:")
        print(context["git_status"] or "(clean)")
        return 0

    if args.command == "security":
        targets = args.paths or ["."]
        paths = []
        for target in targets:
            path = (root / target).resolve()
            paths.extend(iter_source_files(path))
        findings = scan_security(paths)
        if args.json:
            print(json.dumps([finding.as_dict() for finding in findings], indent=2))
        else:
            print(findings_report(findings))
        return 1 if findings else 0

    if args.command == "check":
        paths = []
        for target in args.paths or ["."]:
            paths.extend(iter_source_files((root / target).resolve()))
        syntax_issues = check_python_syntax(paths)
        findings = scan_security(paths)
        report = {
            "checked_files": len(paths),
            "python_syntax_issues": [issue.as_dict() for issue in syntax_issues],
            "security_findings": [finding.as_dict() for finding in findings],
            "review": None,
            "provider_error": None,
        }
        if not args.no_ai:
            review_files = []
            for path in paths[:40]:
                try:
                    content = path.read_text(encoding="utf-8")
                except (UnicodeDecodeError, OSError):
                    continue
                review_files.append(
                    {
                        "path": str(path),
                        "content": content[:12_000],
                    }
                )
            context = {
                "files": review_files,
                "python_syntax_issues": report["python_syntax_issues"],
                "security_findings": report["security_findings"],
            }
            prompt = (
                "Check the supplied code for concrete correctness bugs and explain how "
                "to fix them. Give file paths and line numbers when evidence supports "
                "them, show small proposed changes where useful, and list validation "
                "steps. Do not claim to have edited files. Limit security findings to "
                "defensive, authorized review.\n\n"
                f"{json.dumps(context, indent=2)[:80_000]}"
            )
            try:
                report["review"] = complete(prompt)
            except ProviderError as exc:
                report["provider_error"] = str(exc)
        if args.json:
            print(json.dumps(report, indent=2))
        else:
            print(f"Checked {report['checked_files']} source file(s).")
            if syntax_issues:
                print("Python syntax issues:")
                for issue in syntax_issues:
                    print(f"- {issue.path}:{issue.line}: {issue.message}")
            else:
                print("Python syntax: clean.")
            if findings:
                print(findings_report(findings))
            if report["review"]:
                print("\nCode review and suggested fixes:\n")
                print(report["review"])
            elif report["provider_error"]:
                print(f"\nAI code review unavailable: {report['provider_error']}", file=sys.stderr)
        return 1 if syntax_issues or findings else 0

    if args.command == "ask":
        question = " ".join(args.question)
        context = repository_context(root)
        prompt = (
            f"Repository question:\n{question}\n\n"
            f"Repository context:\n{json.dumps(context, indent=2)}"
        )
        try:
            answer = complete(prompt)
        except ProviderError as exc:
            print(str(exc), file=sys.stderr)
            return 2
        if args.json:
            print(json.dumps({"answer": answer}, indent=2))
        else:
            print(answer)
        return 0

    if args.command == "review":
        change = diff(root, args.base)
        prompt = (
            "Review this Git diff. Identify correctness bugs, security risks, "
            "test gaps, and actionable improvements. If there are no issues, say so.\n\n"
            f"```diff\n{change}\n```"
        )
        try:
            answer = complete(prompt)
        except ProviderError as exc:
            print(str(exc), file=sys.stderr)
            return 2
        print(answer)
        return 0

    if args.command == "brain":
        goal = " ".join(args.goal)
        result = UltronBrain(root).think(goal)
        if args.json:
            print(json.dumps(result.as_dict(), indent=2))
        else:
            print("Reasoning:")
            print(result.reasoning)
            print("\nPlan:")
            for index, step in enumerate(result.plan, 1):
                print(f"{index}. {step.action} - {step.reason}")
            print("\nConclusion:")
            print(result.conclusion)
        return 0

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
