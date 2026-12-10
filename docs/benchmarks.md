# Review benchmarks

Run `python scripts/benchmark.py --config examples/agents.mock.toml --cases benchmarks/cases.json` after installing the package. Use a trusted real provider configuration for quality experiments. Keyword recall is a crude proxy, not semantic accuracy or precision. Mock output is not evidence of review quality.

## Cases

`benchmarks/cases.json` holds 22 small synthetic cases: 18 with a known issue across Python, JavaScript, Go, Java, Rust and Solidity (correctness, security and concurrency), and 4 clean negative controls. Each case has an `id`, `language`, `category`, `code` and `expected` keywords. An expected entry can list alternatives separated by `|`, for example `xss|cross-site|textcontent`; it counts once if any alternative appears in the judge's actionable findings. The 7B result quoted in the README was measured on the original five Python cases, before this set was extended.

Options:

- `--only division,dom-xss` runs selected cases.
- `--summary summary.json` also writes totals: keyword recall, missed cases, negative controls that got actionable findings (`flagged_items`), reviewer errors, time and a per-category breakdown.

The summary is a quick signal for comparing models or prompts. It still needs the manual adjudication described below before it says anything about quality.


## Model comparison

Run the manual Ollama benchmark workflow with either 1.5b (integration smoke) or 7b (quality exploration). The 7b CPU run may take substantially longer. Download the JSON artifact and inspect the judge report and reviewer findings against each case. Keyword recall is not precision: a term may appear in a rejected or incorrect finding. Record missed issues, false positives, incorrect fixes and erroneous verifier removals separately. Neither model is a substitute for human review. No 7b results are claimed until a run is inspected.
