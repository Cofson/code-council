import asyncio
import sys
from pathlib import Path

async def main():
    from mcp import ClientSession, StdioServerParameters
    from mcp.client.stdio import stdio_client
    config = Path(__file__).resolve().parents[1] / "examples" / "agents.mock.toml"
    params = StdioServerParameters(command=sys.executable, args=["-m", "code_council.mcp_server", "--config", str(config)])
    async with stdio_client(params) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()
            tools = await session.list_tools()
            assert {"review_code", "compare_code"} <= {t.name for t in tools.tools}
            result = await session.call_tool("review_code", {"code": "print(1)", "language": "Python"})
            assert not result.isError
            assert "Mock judge" in result.content[0].text
            comparison = await session.call_tool("compare_code", {"old": "print(1)", "new": "print(2)", "language": "Python"})
            assert not comparison.isError
            assert "Mock judge" in comparison.content[0].text

if __name__ == "__main__":
    asyncio.run(main())
