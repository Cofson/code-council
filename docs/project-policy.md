# Project review policy

Pass a trusted policy explicitly:
`code-council review src/app.py --config examples/agents.toml --policy examples/.council.toml`

The [review] table accepts ignore (case-sensitive glob patterns matched against supplied paths), instructions (additional reviewer guidance), and minimum_severity (critical, high, medium, low, info). Findings below the threshold are removed before judging; reviewer summaries and raw responses are not filtered. Rules are AI guidance, not deterministic compliance checks. Existing agent configuration still controls reviewer roles and models.

Policy applies to CLI review and diff only. Diff exits if either input is excluded. Offline estimates respect excluded paths but do not account for extra instruction tokens. The web UI and GitHub workflow do not automatically load contributor-controlled policy. No policy is discovered implicitly.
