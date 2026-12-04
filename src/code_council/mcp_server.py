"""Optional stdio MCP server, using an explicitly selected trusted configuration."""
import argparse
from pathlib import Path
from .council import load_council

def main():
    from mcp.server.fastmcp import FastMCP
    parser = argparse.ArgumentParser()
    parser.add_argument("--config", required=True, type=Path)
    args = parser.parse_args()
    server = FastMCP("Code Council")
    @server.tool()
    def review_code(code: str, language: str = "") -> str:
        """Review supplied code using configured providers; code may leave the machine."""
        return load_council(args.config, log=lambda *_: None).review(code, language).to_markdown()
    @server.tool()
    def compare_code(old: str, new: str, language: str = "") -> str:
        """Compare supplied versions using configured providers."""
        return load_council(args.config, log=lambda *_: None).compare(old, new, language).to_markdown()
    server.run(transport="stdio")

if __name__ == "__main__":
    main()
