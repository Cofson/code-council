# Changelog

## 1.1.1

- A provider that does not answer in time no longer stops the whole run with a Python traceback. That reviewer is reported as failed and the others continue, as the README says.
- Cloud providers get 300 seconds to answer instead of 180. The Gemini free tier can hold requests for minutes when demand is high.
- HTTP errors say what they usually mean, for example a rejected key or a reached rate limit.
- Reviewers no longer see the file separators this tool adds as part of the code. They were reported as syntax errors in Python files.
- Line numbers in a review now match the real files. They restart at 1 for each file instead of running on across files.
- The free Gemini example uses Flash-Lite models first, because `gemini-3.8-flash` is often overloaded on the free tier. It stays as the last fallback.
- When all fallback providers fail, the error gives the reason for each one.
- When every reviewer fails, the command says so and exits with code 1 instead of printing "Done".

## 1.1.0

- Example configurations use current models. `gemini-2.0-flash` has been shut down, so the free Gemini example no longer worked.
- Anthropic calls allow 16,000 output tokens instead of 4,096, because current Claude models think before they answer and that counts toward the limit.
- The Gemini key is sent in a header instead of the URL.
- Added SECURITY.md and CONTRIBUTING.md.
- License changed from MIT to Apache-2.0, the same as the other tools in the set. Version 1.0.0 remains available under MIT.
- `review` accepts folders; `--follow-imports` adds imported local Python, JavaScript and TypeScript modules as read-only context.
- Benchmark set extended to 22 cases in six languages.
- Issue and pull request templates.
- README links are absolute, so they also work on PyPI.

Not tested: the new cloud model names in the examples were not run with live API keys. Only Ollama is validated end to end.

## 1.0.0

- GitHub pull request review, optional inline findings and SARIF artifacts.
- Configurable review policies, provider fallback and offline cost estimates.
- Provider usage and local history Python APIs.
- Experimental MCP server and VS Code extension.
- Docker distribution and benchmark harness.

- Advisory AI verifier preserves original findings and flags concerns without deleting them.
- CLI and web UI usage reporting and local history dashboard.

Validation: offline CI, Docker, package build, MCP and VS Code smoke tests, and Ollama 7B benchmark. Cloud provider live validation remains outstanding. AI findings require human review.
