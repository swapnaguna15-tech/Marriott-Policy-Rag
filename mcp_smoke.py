"""Smoke-test the MCP server over stdio, exactly as Cursor launches it.  python mcp_smoke.py"""
import asyncio, json, sys
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

async def main():
    params = StdioServerParameters(command=sys.executable, args=["mcp_policy/run.py"])
    async with stdio_client(params) as (r, w):
        async with ClientSession(r, w) as s:
            await s.initialize()
            tools = (await s.list_tools()).tools
            for t in tools:
                print(f"  tool: {t.name:<14} readOnly={t.annotations.read_only_hint}  output_schema={'yes' if t.output_schema else 'no'}")
            res = await s.call_tool("search_policy", {"query": "Do I earn points on a stay booked through Expedia?", "region": "EMEA"})
            sc = res.structured_content
            sc = sc.get("result", sc)
            print(f"  search_policy -> status={sc['status']}  conflicts={sc['conflicts']}")

asyncio.run(main())
