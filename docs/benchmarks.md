# Review benchmarks

Run `python scripts/benchmark.py --config examples/agents.mock.toml --cases benchmarks/cases.json` after installing the package. Use a trusted real provider configuration for quality experiments. Keyword recall is a crude proxy, not semantic accuracy or precision. Mock output is not evidence of review quality.


## Model comparison

Run the manual Ollama benchmark workflow with either 1.5b (integration smoke) or 7b (quality exploration). The 7b CPU run may take substantially longer. Download the JSON artifact and inspect the judge report and reviewer findings against each case. Keyword recall is not precision: a term may appear in a rejected or incorrect finding. Record missed issues, false positives, incorrect fixes and erroneous verifier removals separately. Neither model is a substitute for human review. No 7b results are claimed until a run is inspected.
