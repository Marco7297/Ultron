from __future__ import annotations

import json
import ast
import os
import re
import subprocess
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable, Sequence


DEFAULT_IGNORE_DIRS = {
    ".git",
    ".hg",
    ".svn",
    ".venv",
    "venv",
    "node_modules",
    "dist",
    "build",
    "__pycache__",
}


@dataclass(frozen=True)
class Finding:
    rule: str
    severity: str
    path: str
    line: int
    message: str

    def as_dict(self) -> dict:
        return {
            "rule": self.rule,
            "severity": self.severity,
            "path": self.path,
            "line": self.line,
            "message": self.message,
        }


@dataclass(frozen=True)
class CodeIssue:
    path: str
    line: int
    message: str

    def as_dict(self) -> dict:
        return {"path": self.path, "line": self.line, "message": self.message}


SECURITY_RULES = (
    (
        "hardcoded-secret",
        "high",
        re.compile(
            r"""(?ix)\b(api[_-]?key|secret|password|token|client[_-]?secret)\b\s*[:=]\s*["'][^"'\s]{8,}["']"""
        ),
        "Possible hardcoded secret",
    ),
    (
        "dangerous-shell",
        "high",
        re.compile(r"\b(os\.system|subprocess\.call|subprocess\.run)\s*\([^)]*shell\s*=\s*True", re.I),
        "Shell execution may enable command injection",
    ),
    (
        "unsafe-deserialization",
        "high",
        re.compile(r"\b(pickle\.loads?|yaml\.load)\s*\(", re.I),
        "Unsafe deserialization can execute attacker-controlled data",
    ),
    (
        "weak-cipher",
        "medium",
        re.compile(r"\b(md5|sha1)\b\s*\(", re.I),
        "Weak cryptographic primitive",
    ),
    (
        "debug-enabled",
        "medium",
        re.compile(r"\b(DEBUG|debug)\s*=\s*(True|true|1)\b"),
        "Debug mode is enabled",
    ),
)


def run_command(
    args: Sequence[str],
    *,
    cwd: Path | None = None,
    timeout: int = 30,
) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        list(args),
        cwd=str(cwd) if cwd else None,
        capture_output=True,
        text=True,
        timeout=timeout,
        check=False,
    )


def iter_source_files(root: Path) -> Iterable[Path]:
    if root.is_file():
        yield root
        return
    for path in sorted(root.rglob("*")):
        if not path.is_file():
            continue
        if any(part in DEFAULT_IGNORE_DIRS for part in path.parts):
            continue
        if path.suffix.lower() in {
            ".py",
            ".js",
            ".jsx",
            ".ts",
            ".tsx",
            ".go",
            ".rs",
            ".java",
            ".c",
            ".cc",
            ".cpp",
            ".h",
            ".hpp",
            ".cs",
            ".rb",
            ".php",
            ".sh",
            ".yaml",
            ".yml",
            ".json",
            ".toml",
            ".env",
        }:
            yield path


def scan_security(paths: Sequence[Path]) -> list[Finding]:
    findings: list[Finding] = []
    for path in paths:
        try:
            text = path.read_text(encoding="utf-8")
        except (UnicodeDecodeError, OSError):
            continue
        for line_number, line in enumerate(text.splitlines(), 1):
            for rule, severity, pattern, message in SECURITY_RULES:
                if pattern.search(line):
                    findings.append(
                        Finding(
                            rule=rule,
                            severity=severity,
                            path=str(path),
                            line=line_number,
                            message=message,
                        )
                    )
    return findings


def check_python_syntax(paths: Sequence[Path]) -> list[CodeIssue]:
    """Parse Python source without executing it."""
    issues: list[CodeIssue] = []
    for path in paths:
        if path.suffix.lower() != ".py":
            continue
        try:
            source = path.read_text(encoding="utf-8")
            ast.parse(source, filename=str(path))
        except SyntaxError as exc:
            issues.append(
                CodeIssue(
                    path=str(path),
                    line=exc.lineno or 1,
                    message=exc.msg,
                )
            )
        except (UnicodeDecodeError, OSError):
            continue
    return issues


def repository_context(root: Path, *, max_files: int = 40) -> dict:
    files = list(iter_source_files(root))[:max_files]
    context_files = []
    for path in files:
        try:
            content = path.read_text(encoding="utf-8")
        except (UnicodeDecodeError, OSError):
            continue
        context_files.append(
            {
                "path": str(path.relative_to(root)) if path.is_relative_to(root) else str(path),
                "content": content[:12_000],
            }
        )

    git_status = run_command(["git", "status", "--short"], cwd=root)
    return {
        "root": str(root.resolve()),
        "git_status": git_status.stdout if git_status.returncode == 0 else "",
        "files": context_files,
    }


def diff(root: Path, base: str = "HEAD") -> str:
    result = run_command(["git", "diff", "--no-ext-diff", base, "--"], cwd=root)
    if result.returncode != 0:
        return f"git diff failed: {result.stderr.strip()}"
    return result.stdout or ""


def findings_report(findings: Sequence[Finding]) -> str:
    if not findings:
        return "No security findings detected."
    lines = [f"{len(findings)} security finding(s):"]
    for finding in findings:
        lines.append(
            f"- [{finding.severity.upper()}] {finding.path}:{finding.line} "
            f"{finding.rule}: {finding.message}"
        )
    return "\n".join(lines)
