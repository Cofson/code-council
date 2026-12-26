# Offline cost estimation

Run before sending any source code to a provider:

```bash
code-council review app.py --config agents.toml --estimate --rates rates.toml
```

The diff command accepts the same flags. No API keys are needed. Set --output-tokens to change the assumed response length (default 1500 per call).

Supply current USD per million token rates in a TOML file, for example (illustrative prices only):

```toml
[openai."gpt-6.2-sol"]
input = 2.50
output = 10.00
```

Consult provider pricing pages for actual rates: https://developers.openai.com/api/docs/pricing, https://www.anthropic.com/pricing, https://ai.google.dev/gemini-api/docs/pricing.

Unknown rates produce null rather than a misleading zero total. Mock and Ollama have zero estimated API fees, excluding hardware and electricity. Token counts are approximate byte-based scenarios with prompt overhead and downstream review context allowances. This is neither a spending cap nor actual usage tracking. Retries, reasoning tokens, caching and other charges are excluded.
