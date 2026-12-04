# MCP server

Install Code Council and `mcp>=1,<2` in the same Python environment. Configure a trusted MCP client to run `python -m code_council.mcp_server --config /absolute/path/agents.toml` over stdio. Tools accept source text, not filesystem paths. Configured providers may receive that text. No remote transport is enabled.
