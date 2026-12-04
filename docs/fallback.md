# Provider fallback

Add an explicit ordered fallback list to a reviewer, judge or verify table:
```toml
fallback = [{provider = "openai", model = "gpt-4o-mini"}]
```
Only configured alternatives receive prompts after failure. This may share source code with additional providers and incur additional charges. No automatic latency or price optimization, retries, or usage attribution is implemented. A successful nonempty response stops the chain; semantic validation remains the caller's responsibility.
