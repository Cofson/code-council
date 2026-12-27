# code-council

[![tests](https://github.com/Cofson/code-council/actions/workflows/tests.yml/badge.svg)](https://github.com/Cofson/code-council/actions/workflows/tests.yml) [![license](https://img.shields.io/badge/license-Apache--2.0-blue.svg)](https://github.com/Cofson/code-council/blob/main/LICENSE) [![PyPI](https://img.shields.io/pypi/v/code-council.svg)](https://pypi.org/project/code-council/)

Multi-agent code review. Several LLM reviewers read your code, each from its own angle, and a judge merges what they found into one prioritised report. It has two modes:

- **Review:** paste code (a function, a file, several files) and get improvement suggestions based on established best practices.
- **Compare:** paste an old and a new version and find out what got better, what got worse, and what new problems the change introduced.

It runs as a CLI or a local web UI. It only gives suggestions and never changes your code.

> **The question it answers:** What is wrong with this code?
>
> Part of a [set of open-source tools](https://github.com/Cofson) for checking the work before you trust it.

**Status:** 1.1 on [PyPI](https://pypi.org/project/code-council/). Validated end to end with local models through Ollama; cloud providers are not covered by live tests yet ([limits](#limits)).

For specifications, and for checking code against one, use [spec-council](https://github.com/Cofson/spec-council). code-council needs no spec: it judges the code itself.

```mermaid
flowchart LR
    A[Code<br/>or old + new version] --> R1[Correctness]
    A --> R2[Security]
    A --> R3[Maintainability]
    A --> R4[Performance]
    R1 & R2 & R3 & R4 --> J[Judge<br/>merges, de-duplicates, ranks]
    J --> V[Fact-check<br/>flags questionable suggestions]
    V --> O[Report<br/>fix first · disagreements · nice to have]
```

## Why several reviewers

One model asked to "review this code" tends to give a generic, evenly weighted list. Reviewers with narrow roles go deeper in their own area, and they sometimes disagree, for example security against simplicity or performance against readability. The judge shows those conflicts openly instead of hiding them in an average. You can also mix providers, so one model's blind spots get caught by another.

## Features

- **Configurable reviewers.** Each one is defined in TOML: name, role in plain words, provider and model. Add, remove or rewrite roles freely.
- **Several providers.** Anthropic, OpenAI, Gemini and local models through Ollama, mixed in one council, called over plain HTTP. No SDKs and no runtime dependencies.
- **Structured findings.** Every finding has a severity, a location (line or symbol), the issue, a suggestion and an optional fix snippet. Findings are sorted by severity.
- **Fact-check pass.** An optional AI verifier flags questionable findings without deleting the original suggestions. It can be wrong; human review is required.
- **Diff mode.** Findings are labelled `improved`, `regressed`, `new` or `unchanged`, and the run ends with a verdict: better, worse, mixed or same.
- **Parallel reviewers.** Reviewers run concurrently up to the configured parallelism limit.
- **Fault tolerant.** If one reviewer fails (bad key, timeout), the rest still report and the error is shown.
- **Local web UI.** Paste code, read the report, download it as Markdown. API keys stay on the server side.
- **Offline mode.** A mock provider runs the whole flow without API keys, for demos and tests.

## Quick start

`pip install code-council` installs the published package. Clone the repository for the example configurations and for development:

```bash
git clone https://github.com/Cofson/code-council
cd code-council
pip install -e .

# Offline demo, no API keys (placeholder output)
code-council serve --config examples/agents.mock.toml
# open http://127.0.0.1:8765
```

### Free options

**Local with Ollama.** Free, no API key, and the code never leaves your machine:

```bash
# install Ollama from https://ollama.com, then:
ollama pull qwen2.5-coder:32b      # ~20 GB, needs ~24 GB VRAM; use :14b or :7b on smaller GPUs
code-council serve --config examples/agents.ollama.toml
```

**Gemini free tier.** Get a free key at aistudio.google.com:

```bash
export GEMINI_API_KEY=...
code-council serve --config examples/agents.gemini-free.toml
```

Both configs run reviewers one after another, which suits a single GPU and free-tier rate limits.

### Paid APIs

With real models:

```bash
export ANTHROPIC_API_KEY=...
export OPENAI_API_KEY=...
export GEMINI_API_KEY=...

code-council serve --config examples/agents.toml

# or from the command line
code-council review src/app.py src/db.py --config examples/agents.toml
code-council diff examples/orders_old.py examples/orders_new.py --config examples/agents.toml
```

CLI runs write `runs/<timestamp>/report.md` and `report.json`.

### Folders and imported code

`review` also takes folders. It picks up supported source files and skips `.git`, `node_modules`, virtual environments, build output and files that are not UTF-8 text. A project policy's `ignore` patterns apply to every file found.

```bash
code-council review src/ --config examples/agents.toml
code-council review src/app/service.py --follow-imports --config examples/agents.toml
code-council review src/app/service.py --follow-imports 2 --root . --config examples/agents.toml
```

`--follow-imports [DEPTH]` adds the local Python modules and JavaScript/TypeScript files that the reviewed files import (depth 1 by default) as read-only context, so reviewers can see definitions that live in other files. Context files are labelled as not under review. Standard library and installed packages are not followed. Python imports are resolved from `--root` (default: the current folder) and its `src/` folder, and relative imports from the importing file. If context would push the input over the size limit, the extra files are skipped and listed.

For JavaScript and TypeScript, relative `import`, `export ... from`, `import()` and `require()` paths (`./x`, `../y`) are followed in `.js`, `.ts`, `.tsx`, `.mjs` and `.cjs` files, including paths without an extension and folders with an `index` file. Only files inside `--root` are added; packages from `node_modules` and path aliases are not followed.

The `examples/orders_*.py` pair is a small refactor to try diff mode on. The old version builds SQL by string concatenation and the new one uses a parameterised query.

![code-council comparing two versions with a free local model](https://raw.githubusercontent.com/Cofson/code-council/main/docs/ui-diff-ollama-top.jpg)

*A real run in compare mode: three reviewers, a judge and a fact-check pass on Qwen2.5-Coder 32B through Ollama, on a MacBook, at no cost. [Full-page screenshot](https://github.com/Cofson/code-council/blob/main/docs/ui-diff-ollama.jpg).*

**Real output, unedited, across three iterations:**

- [First run](https://github.com/Cofson/code-council/blob/main/docs/example-report-ollama-before.md). All three reviewers flagged the SQL injection as critical and the verdict was right. But the judge listed already-fixed issues as things to fix, and no reviewer noticed that `apply_discount` still doesn't validate its input.
- [After rewriting the diff-mode judge prompt](https://github.com/Cofson/code-council/blob/main/docs/example-report-ollama-after.md). The report now separates **What improved** from **Still to fix**, and the `apply_discount` check is caught. Two weak suggestions remained: renaming the SELECT columns is not useful, and the tip to use `with sqlite3.connect(...)` instead of `closing(...)` is wrong, because a sqlite3 connection used as a context manager commits or rolls back but does not close. These led to the **fact-check pass** and stricter reviewer rules (no renaming of things defined outside the code, no fix unless it is known to be correct). The reports are kept unedited as a record of the problems these changes address.
- [With stricter reviewers and the fact-check pass](https://github.com/Cofson/code-council/blob/main/docs/example-report-ollama-factcheck.md). Both wrong suggestions are gone, and "Still to fix" holds only the one real remaining issue: `apply_discount` doesn't reject negative prices or percentages over 100. The verdict, *better*, is correct.

Treat the report as a reviewer's opinion, not a guarantee. Larger models and mixed providers catch more.

## Automated GitHub PR reviews

After merging the workflow into your default branch, configure repository Actions secrets `ANTHROPIC_API_KEY`, `OPENAI_API_KEY` and `GEMINI_API_KEY` for the example mixed-provider council. The workflow skips reviews if any key is missing. It reviews non-draft same-repository PRs on open, update or reopen and updates one bot comment. Forks are skipped. It checks out only the trusted base revision, never the PR head, and sends selected patch text to the configured external providers. Review only code you are authorized to disclose. The report is advisory, patch-only, and limited to 15 supported files and 30,000 characters; skipped files are counted. API usage may incur costs. The first review can run only after the workflow is merged.

## Config

```toml
[run]
parallel = 4

[[reviewers]]
name = "Correctness"
role = "Find bugs, wrong logic, unhandled edge cases, error handling gaps and race conditions."
provider = "anthropic"
model = "claude-sonnet-5-6"

[[reviewers]]
name = "Security"
role = "Find security issues. Think like an attacker."
provider = "openai"
model = "gpt-6.2-sol"

[judge]
provider = "anthropic"
model = "claude-sonnet-5-6"
```

Model names change often. Use the ones your accounts have access to.

## More documentation

- [Fallback providers](https://github.com/Cofson/code-council/blob/main/docs/fallback.md)
- [Project policy](https://github.com/Cofson/code-council/blob/main/docs/project-policy.md)
- [Advanced PR review](https://github.com/Cofson/code-council/blob/main/docs/advanced-review.md) (raw AI findings are not verified)
- [Cost estimates](https://github.com/Cofson/code-council/blob/main/docs/cost-estimation.md) (not billing totals)
- [Local history](https://github.com/Cofson/code-council/blob/main/docs/history.md)
- [MCP server](https://github.com/Cofson/code-council/blob/main/docs/mcp.md) (optional dependency)
- [VS Code extension](https://github.com/Cofson/code-council/blob/main/extensions/vscode/README.md) (development host)
- [Docker](https://github.com/Cofson/code-council/blob/main/docs/docker.md)
- [Benchmarks](https://github.com/Cofson/code-council/blob/main/docs/benchmarks.md)
- [Release readiness](https://github.com/Cofson/code-council/blob/main/docs/release-1.0.md)

## Limits

- **Context, not repository.** The reviewers see only the code you give them. In the CLI, `--follow-imports` adds imported local Python modules and relative JS/TS files as context; other languages and the web UI see only what you paste. Reviewers can't run the code, so a finding about something defined elsewhere may still be wrong. The input limit is 120,000 characters per run.
- **LLM findings are suggestions.** They can be wrong or miss things. Treat the report as a reviewer's opinion, not a verdict, and keep your tests and human review.
- **Your code goes to the provider you configure.** Remote providers receive the submitted source. Do not submit secrets or code you are not authorized to share; use Ollama to keep it on your machine.
- **Cost.** Each run normally makes one call per reviewer, one for the judge and an optional fact-check call; fallback attempts can add calls.
- **Testing.** The test suite covers the full flow, the CLI and the web API offline with the mock provider, and the Ollama provider against a fake server. Real runs so far: local Qwen2.5-Coder 32B via Ollama (reports above). The manual live-validation workflow also exercises Ollama on a CPU runner with Qwen2.5-Coder 1.5B. Cloud providers are not covered by that live test. The 7B benchmark on five synthetic cases identified all four expected issues on manual inspection (75% keyword recall), with no findings on the single clean control. This is not a general accuracy estimate.

## Development

```bash
pip install -e ".[dev]"
pytest -q
```

## How this was built

Directed by Filip Dimitrijević (scope, priorities, review) and built with AI assistance (Claude).

## The toolset

Five separate tools with one idea behind them: check the work before you trust it. Each shows its evidence, says what it does not know, and leaves the decision to a person.

| Tool | Question it answers | What it does |
|---|---|---|
| [spec-council](https://github.com/Cofson/spec-council) | Did we build what we meant, and what will it cost? | Turns an idea into a reviewed, locked spec, estimates the build, then checks the code against it |
| **code-council** (this repository) | What is wrong with this code? | Several AI reviewers with narrow roles, one merged report |
| [noetivus](https://github.com/Cofson/noetivus) | Where do the tokens and money go, and did a change help? | Local Claude Code cost report with before/after comparison |
| [pq-council](https://github.com/Cofson/pq-council) | Who is ready for quantum computers, and what is the evidence? | Post-quantum readiness of crypto networks and financial institutions |
| [launch-risk-radar](https://github.com/Cofson/launch-risk-radar) | What is known, and not known, about this new token? | Self-hosted research scanner for token launches |

spec-council and noetivus also work together: spec-council estimates a build, noetivus measures what it really cost.

## License

[Apache-2.0](https://github.com/Cofson/code-council/blob/main/LICENSE). Version 1.0.0 was published under the MIT License and remains available under those terms. Built by [Filip Dimitrijević](https://github.com/Cofson). See also [SECURITY.md](https://github.com/Cofson/code-council/blob/main/SECURITY.md) and [CONTRIBUTING.md](https://github.com/Cofson/code-council/blob/main/CONTRIBUTING.md).
