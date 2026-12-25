
import json
import httpx

from google import genai
from google.genai import types

from mcp import ClientSession
from mcp.client.streamable_http import streamable_http_client

from app.agent.prompts import GENIE_SYSTEM_PROMPT
from app.core.config import (
    GEMINI_API_KEY,
    GEMINI_MODEL,
    MCP_SERVER_URL,
    validate_agent_config,
)

MAX_TOOL_ITERATIONS = 8


def convert_mcp_tools_to_gemini(mcp_tools: list) -> list:
    declarations = []

    for tool in mcp_tools:
        declarations.append(
            types.FunctionDeclaration(
                name=tool.name,
                description=tool.description or "",
                parameters_json_schema=tool.input_schema,
            )
        )

    return [types.Tool(function_declarations=declarations)]


def extract_tool_result(result) -> dict:
    if result.structured_content is not None:
        return result.structured_content

    text_parts = [
        item.text for item in result.content if hasattr(item, "text")
    ]

    combined_text = "\n".join(text_parts)

    if not combined_text:
        return {"result": None}

    try:
        return {"result": json.loads(combined_text)}
    except json.JSONDecodeError:
        return {"result": combined_text}


async def execute_mcp_tool(
    session: ClientSession,
    tool_name: str,
    arguments: dict,
) -> dict:
    try:
        result = await session.call_tool(
            tool_name,
            arguments=arguments,
        )

        if result.is_error:
            return {
                "success": False,
                "error": extract_tool_result(result),
            }

        return {
            "success": True,
            "data": extract_tool_result(result),
        }

    except Exception as exc:
        return {
            "success": False,
            "error": str(exc),
        }


def build_conversation_contents(
    message: str,
    history: list[dict[str, str]] | None = None,
) -> list[types.Content]:
    contents = []

    for item in history or []:
        role = item["role"]

        if role == "assistant":
            role = "model"

        if role not in ("user", "model"):
            continue

        contents.append(
            types.Content(
                role=role,
                parts=[types.Part(text=item["content"])],
            )
        )

    contents.append(
        types.Content(
            role="user",
            parts=[types.Part(text=message)],
        )
    )

    return contents


async def run_genie(
    message: str,
    access_token: str,
    history: list[dict[str, str]] | None = None,
) -> str:
    if not message or not message.strip():
        raise ValueError("Message cannot be empty.")

    if not access_token:
        raise ValueError("An access token is required.")

    validate_agent_config()

    headers = {
        "Authorization": f"Bearer {access_token}"
    }

    client = genai.Client(api_key=GEMINI_API_KEY)

    try:
        async with httpx.AsyncClient(
            headers=headers,
            timeout=60.0,
        ) as http_client:

            async with streamable_http_client(
                MCP_SERVER_URL,
                http_client=http_client,
            ) as (read_stream, write_stream):

                async with ClientSession(
                    read_stream,
                    write_stream,
                ) as session:

                    await session.initialize()

                    mcp_result = await session.list_tools()

                    gemini_tools = convert_mcp_tools_to_gemini(
                        mcp_result.tools
                    )

                    contents = build_conversation_contents(
                        message=message,
                        history=history,
                    )

                    for iteration in range(MAX_TOOL_ITERATIONS):
                        response = await client.aio.models.generate_content(
                            model=GEMINI_MODEL,
                            contents=contents,
                            config=types.GenerateContentConfig(
                                system_instruction=GENIE_SYSTEM_PROMPT,
                                tools=gemini_tools,
                                temperature=0.2,
                            ),
                        )

                        if not response.candidates:
                            return (
                                "I couldn't generate a response. "
                                "Please try again."
                            )

                        candidate_content = (
                            response.candidates[0].content
                        )

                        if candidate_content is None:
                            return (
                                "I couldn't generate a response. "
                                "Please try again."
                            )

                        function_calls = response.function_calls

                        if not function_calls:
                            return (
                                response.text
                                or "I couldn't generate a response."
                            )

                        contents.append(candidate_content)

                        function_responses = []

                        for function_call in function_calls:
                            tool_name = function_call.name
                            arguments = function_call.args or {}

                            tool_result = await execute_mcp_tool(
                                session=session,
                                tool_name=tool_name,
                                arguments=arguments,
                            )

                            function_response = types.FunctionResponse(
                                name=tool_name,
                                id=function_call.id,
                                response=tool_result,
                            )

                            function_responses.append(
                                types.Part(
                                    function_response=function_response
                                )
                            )

                        contents.append(
                            types.Content(
                                role="user",
                                parts=function_responses,
                            )
                        )

                    return (
                        "I reached the maximum number of tool operations "
                        "for this request. Please try a simpler request."
                    )

    finally:
        await client.aio.aclose()
        client.close()
