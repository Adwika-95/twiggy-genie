import asyncio
import httpx

from mcp import ClientSession
from mcp.client.streamable_http import streamable_http_client


async def main():
    token_response = httpx.post(
        "http://127.0.0.1:8001/api/eval/token",
        json={
            "diet": "veg",
            "allergens": [],
            "city": "Chennai",
            "budget": 500,
        },
        timeout=15,
    )
    token_response.raise_for_status()

    token = token_response.json()["access_token"]

    async with httpx.AsyncClient(
        headers={"Authorization": f"Bearer {token}"},
        timeout=30,
    ) as http_client:

        async with streamable_http_client(
            "http://127.0.0.1:8001/mcp/",
            http_client=http_client,
        ) as (read_stream, write_stream):

            async with ClientSession(
                read_stream,
                write_stream,
            ) as session:

                await session.initialize()

                result = await session.list_tools()

                print("\nAuthenticated MCP connection successful!")
                print("\nRegistered tools:")

                for tool in result.tools:
                    print(f"- {tool.name}")

                print(f"\nTotal tools: {len(result.tools)}")


if __name__ == "__main__":
    asyncio.run(main())