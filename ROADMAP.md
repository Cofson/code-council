# Roadmap

What Code Council does today, what is in progress and what comes next. Items move up as they are verified, not when the code lands. See [CHANGELOG.md](CHANGELOG.md) for released changes.

## Shipped in 1.0

- Review and compare modes, CLI and local web UI
- Configurable reviewers, judge and advisory fact-check pass
- Anthropic, OpenAI, Gemini and Ollama providers, with fallback
- GitHub pull request review with optional inline findings and SARIF
- Project policies, offline cost estimates, usage reporting, opt-in local history
- Docker image, PyPI publishing workflow, benchmark harness
- Experimental: MCP server and VS Code extension

## In progress

- **Folder input and imported context.** `review` takes folders, and `--follow-imports` adds imported local Python modules as read-only context. Addresses the "context, not repository" limit for Python projects.
- **Larger benchmark set.** 22 cases across six languages with negative controls, alternative keywords and a summary report.

## Next

1. **Cloud provider live validation.** Run Anthropic, OpenAI and Gemini against controlled inputs and record the results. This needs real API keys, so it is a manual step. Until then, only Ollama is validated end to end.
2. **Adjudicated benchmark run.** Run the extended set on Ollama 7B and on at least one cloud model. Label misses, false positives, wrong fixes and wrong verifier flags by hand, and publish the adjudicated numbers next to the keyword proxy.
3. **Import following beyond Python.** JavaScript/TypeScript (relative `import`/`require`) and Go (packages within the module).
4. **Folder and context input in the web UI and PR review.** Reuse the same context collection so the PR workflow can include unchanged files that changed code depends on.
5. **MCP and VS Code out of experimental.** End-to-end tests with real clients, then a Marketplace listing for the extension.
6. **Precision tracking.** Turn the negative-control signal into a regular metric, with more clean cases and a false-positive rate in the summary.

## Not planned

- Automatic code changes. Code Council only gives suggestions.
- Running or executing the reviewed code.
- Hosted service. It runs locally, in your CI or in your container.
