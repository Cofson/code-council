# Publishing Code Council

The package workflow builds a wheel and source distribution, checks metadata with Twine, and smoke-tests the installed CLI and bundled web UI. Publishing is restricted to published, non-prerelease GitHub releases with a tag matching the version in pyproject.toml (for example v0.1.0).

## One-time setup

1. Confirm the distribution name `code-council` is available on PyPI or that you control the existing project. If unavailable, choose a new name and update the package metadata and instructions.
2. In PyPI, create a pending trusted publisher (or add a trusted publisher to the existing project): owner Cofson, repository code-council, workflow publish.yml, environment pypi.
3. In GitHub repository Settings > Environments, create pypi and restrict deployments to release tags; require approval where supported.
4. Merge the publishing workflow and wait for successful build checks.
5. Publish a GitHub release for the matching version. The workflow uploads distributions using short-lived OIDC credentials, without a PyPI API token.

Do not publish a release until the package name and publisher ownership are verified. A published version cannot be overwritten; bump the version for subsequent releases.

## Installation after successful publication

Use a virtual environment:

```bash
python -m venv .venv
# macOS/Linux:
source .venv/bin/activate
# Windows PowerShell: .venv\Scripts\Activate.ps1
python -m pip install code-council
code-council --help
```

Example configuration files are not currently installed by the wheel. Download an agents TOML file from the matching GitHub release tag (examples/agents.mock.toml for offline testing) and pass its local path:

```bash
code-council serve --config agents.mock.toml
```

The GitHub repository remains the source for example files. Publication is not performed by opening or merging this PR.
