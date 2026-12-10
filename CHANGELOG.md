# Changelog

## Unreleased

- `review` accepts folders; `--follow-imports` adds imported local Python modules as read-only context.

## 1.0.0

- GitHub pull request review, optional inline findings and SARIF artifacts.
- Configurable review policies, provider fallback and offline cost estimates.
- Provider usage and local history Python APIs.
- Experimental MCP server and VS Code extension.
- Docker distribution and benchmark harness.

- Advisory AI verifier preserves original findings and flags concerns without deleting them.
- CLI and web UI usage reporting and local history dashboard.

Validation: offline CI, Docker, package build, MCP and VS Code smoke tests, and Ollama 7B benchmark. Cloud provider live validation remains outstanding. AI findings require human review.
