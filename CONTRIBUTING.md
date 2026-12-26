# Contributing

Thanks for helping. code-council is licensed under the [Apache License 2.0](LICENSE); contributions are accepted under the same license.

## Getting started

Python 3.11 or newer. The package has no runtime dependencies.

```bash
pip install -e ".[dev]"
pytest -q
```

The tests run offline and need no API keys. To try the whole flow without a key, run `code-council serve --config examples/agents.mock.toml`.

Open a pull request with a focused change: the problem, the change, tests, and any limitation it leaves. Never commit API keys, private code or reports made from it. Discuss larger features in an issue first.

## Most useful contributions

1. **Results with cloud models.** Only Ollama is validated end to end. A report from a run with Anthropic, OpenAI or Gemini on code you may share helps most.
2. **Benchmark cases**, especially clean code that should produce no findings. See [docs/benchmarks.md](docs/benchmarks.md).
3. **False alarms and missed bugs**, with a small example that shows them.

The [roadmap](ROADMAP.md) lists what comes next and what is not planned.
