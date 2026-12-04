# Advanced PR review

The workflow reviews selected patches individually and reuses exact matches from its per-PR cache. Cache keys include engine Python files, configuration, path and patch. Cached reports contain source-derived model output; do not use this cache for confidential source in public repositories. Model changes behind a provider alias are not detected. Delete caches to force a fresh review.

SARIF is available as a workflow artifact, not automatically uploaded to GitHub Code Scanning. It contains raw, unverified reviewer findings with explicit numbered patch locations mapped to added source lines. The judge's fact-checked Markdown remains the summary. Findings without precise locations are omitted from SARIF.

Set repository variable COUNCIL_INLINE=true to enable up to 20 inline suggestions per run. They are marked unverified and deduplicated for the same commit and finding. Historical comments are retained; GitHub may mark them outdated. No code is modified and no merge is blocked.

Per-file review trades cross-file context for cache reuse. Patch and file budgets still apply. Forks and drafts remain excluded.
