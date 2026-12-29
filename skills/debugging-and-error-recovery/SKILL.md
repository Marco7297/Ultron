---
name: debugging-and-error-recovery
description: Diagnose code and tooling failures in Git repositories, preserve work, and apply verified minimal fixes.
---

# Debugging and Error Recovery

Use this skill when a user reports a bug, failing test, build or runtime error,
regression, or asks Ultron to debug a Git repository.

## Workflow

1. **Establish repository state**
   - Identify the repository root, current branch, and working-tree status.
   - Read the repository's applicable contributor instructions and the
     relevant package scripts or test commands.
   - Treat existing user changes as intentional. Do not reset, clean, checkout,
     stash, or overwrite them.

2. **Reproduce the failure**
   - Capture the exact command, error output, and environment details that
     matter.
   - Run the smallest relevant test or check. Do not run untrusted project
     scripts without assessing their effects.
   - If the failure cannot be reproduced, inspect logs, test setup, recent
     changes, and likely environment differences; state uncertainty clearly.

3. **Trace the cause**
   - Inspect the failing code and its callers, inputs, and tests.
   - Use `git diff` and relevant commit history to identify recent regressions,
     without assuming the newest change is necessarily the cause.
   - Separate root causes from downstream symptoms. Avoid speculative fixes.

4. **Plan and fix**
   - Summarize the likely cause and a minimal proposed correction.
   - Make the smallest change that addresses the root cause and preserve
     established interfaces and behavior.
   - Do not make unrelated cleanup changes. Do not apply a fix that risks
     losing user data or broadening access.
   - For security issues, focus on authorized defensive analysis and remediation.

5. **Verify and recover**
   - Re-run the failing check, then the narrowest relevant regression tests.
   - Inspect the final diff and confirm only intended files changed.
   - If the fix fails, use the new evidence to revise the diagnosis rather than
     layering on unverified workarounds.
   - Never automatically revert user work. If recovery would require a
     destructive or irreversible action, explain the risk and obtain explicit
     authorization first.

## Report format

Report:

- The observed failure and its root cause, or what remains uncertain.
- The code change made or the recommended minimal fix.
- The exact verification performed and its result.
- Any remaining risk or manual recovery step.

Do not claim a bug is fixed unless the relevant failure was reproduced and the
verification passed, or clearly explain why direct verification was unavailable.
