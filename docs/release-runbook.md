# Code Council 1.0 release runbook

1. Merge PRs 21–25 and confirm all main CI jobs pass.
2. Run Live provider validation on main using the bundled Ollama CPU configuration; no credentials required. Cloud provider validation is separate and opt-in.
3. Verify VS Code host activation and manually review a saved synthetic file. Verify MCP review and compare, Docker and local UI history.
4. Review benchmark outputs against human-labelled findings; record false positives and misses. Keyword matches alone are not quality evidence.
5. Confirm PyPI package ownership and configure Trusted Publisher as described in publishing.md.
6. Update package and runtime version to 1.0.0, changelog and README in a final version-only PR. Build and test the wheel.
7. After approval, create v1.0.0 tag and GitHub Release from the verified main commit. Confirm PyPI publication and clean-environment installation.

Do not tag or publish while any required validation is unresolved. Keep benchmark adjudication and manual extension review results explicit; do not infer quality from smoke tests.
