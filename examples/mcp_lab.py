"""Local MCP 2025-11-25 interoperability exercise with a read-only public tool."""
import asyncio
import sys

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client
from mcp.server.fastmcp import FastMCP

from examples.retrieval_lab import rank, visible

server = FastMCP("helpdesk")


@server.tool()
def find_notice(question: str) -> list[str]:
    """Find public IT notice IDs. Results are candidates only."""
    if not 1 <= len(question.strip()) <= 120:
        raise ValueError("问题长度应为 1 到 120 字")
    return rank(question, visible("public"))["rrf"][:2]


async def probe():
    params = StdioServerParameters(command=sys.executable, args=["-m", "examples.mcp_lab", "serve"])
    async with stdio_client(params) as streams, ClientSession(*streams) as client:
        info = await client.initialize()
        tools = await client.list_tools()
        print(info.protocolVersion, [tool.name for tool in tools.tools])
        good = await client.call_tool("find_notice", {"question": "VPN 申请入口"})
        bad = await client.call_tool("find_notice", {"question": " "})
        print(good.structuredContent, "空输入报错", bad.isError)
        return info.protocolVersion, good.structuredContent, bad.isError


if __name__ == "__main__":
    if sys.argv[1:] == ["serve"]:
        server.run(transport="stdio")
    else:
        asyncio.run(asyncio.wait_for(probe(), timeout=30))
