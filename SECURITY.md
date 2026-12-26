# Security

## Reporting a vulnerability

Report suspected vulnerabilities privately through GitHub: on the repository page, open **Security → Report a vulnerability**. Do not open a public issue for a vulnerability, and do not include API keys, private code or customer data. Include the affected version or commit, the steps to reproduce and the impact.

## What code-council does with your data

- **Reviewed code is sent to the providers you configure.** With Ollama on your own machine it stays there. Do not send secrets or code you are not authorized to share.
- **API keys** are read from environment variables, stay on the server side of the web UI and are sent only to the matching provider.
- **The web UI** is meant for local use and listens on 127.0.0.1 by default. It has no user accounts, so do not expose it to a network without your own access control.
- **The pull request workflow** checks out only the trusted base revision, never the pull request head, and skips forks.
- **Reviewed code is untrusted input to the models.** Findings can be wrong or manipulated, so a person decides.

Reports about anything that breaks these properties are especially welcome.
