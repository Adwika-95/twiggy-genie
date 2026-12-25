
import asyncio
import httpx

from app.agent.genie import inspect_genie_connection


BASE_URL = "http://127.0.0.1:8000"


def main():
    # Generate a temporary evaluation account and JWT.
    response = httpx.post(
        f"{BASE_URL}/api/eval/token",
        json={
            "diet": "veg",
            "allergens": [],
            "city": "Chennai",
            "budget": 500,
        },
        timeout=30,
    )

    response.raise_for_status()

    token = response.json()["access_token"]

    print("PASS: Evaluation JWT generated")

    # Discover MCP tools using the authenticated JWT.
    result = asyncio.run(
        inspect_genie_connection(token)
    )

    print("\nGemini model:", result["gemini_model"])
    print("MCP tools discovered:", result["mcp_tool_count"])

    for tool_name in result["mcp_tools"]:
        print(" -", tool_name)

    print(
        "\nGemini declarations:",
        result["gemini_declarations"],
    )

    assert result["mcp_tool_count"] == 8
    assert result["gemini_declarations"] == 8

    print("\nALL DISCOVERY CHECKS PASSED!")


if __name__ == "__main__":
    main()
