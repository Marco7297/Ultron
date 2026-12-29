# Ultron
Ultron — an AI coding and security agent for local development and GitHub repositories
# Ultron

Ultron is a dependency-light Python CLI for local coding and security workflows.
It can inspect a repository, scan source files for common security risks, ask a
configured AI provider about repository context, and review Git diffs.

## Install

```bash
python -m pip install -e .
```

## Quick start

Initialize local configuration:

```bash
ultron init
```

Show repository status:

```bash
ultron status
```

Scan the current repository:

```bash
ultron security
```

Produce machine-readable findings:

```bash
ultron security --json
```

Review uncommitted changes with an OpenAI-compatible provider:

```bash
export ULTRON_API_KEY="..."
ultron review
```

Ask about the repository:

```bash
ultron ask "What does this project do and where should I start?"
```

Check code and get suggested fixes:

```bash
ultron check
```

With no AI provider configured, run the local syntax and security checks only:

```bash
ultron check --no-ai
```

AI suggestions are advisory; Ultron does not apply edits automatically.

## Configuration

- `ULTRON_API_KEY` or `OPENAI_API_KEY`: provider API key
- `ULTRON_API_BASE`: OpenAI-compatible chat completions endpoint
- `ULTRON_MODEL`: model name (default: `gpt-4o-mini`)
