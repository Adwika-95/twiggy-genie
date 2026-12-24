
import asyncio
import json
import uuid

import httpx

from mcp import ClientSession
from mcp.client.streamable_http import streamable_http_client


BASE_URL = "http://127.0.0.1:8000"


def extract_data(result):
    """Extract JSON data from an MCP tool response."""

    if result.is_error:
        messages = [
            item.text
            for item in result.content
            if hasattr(item, "text")
        ]
        raise RuntimeError(
            "MCP tool failed: " + " ".join(messages)
        )

    structured = getattr(result, "structuredContent", None)

    if structured is not None:
        return structured

    for item in result.content:
        if hasattr(item, "text"):
            try:
                return json.loads(item.text)
            except json.JSONDecodeError:
                continue

    raise RuntimeError("Could not decode MCP tool response.")


async def call_tool(session, name, arguments=None):
    """Call a tool and return its decoded response."""

    result = await session.call_tool(
        name,
        arguments=arguments or {},
    )
    return extract_data(result)


async def main():

    # 1. Obtain an authenticated evaluation user token.
    token_response = httpx.post(
        f"{BASE_URL}/api/eval/token",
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
            f"{BASE_URL}/mcp/",
            http_client=http_client,
        ) as (read_stream, write_stream):

            async with ClientSession(
                read_stream,
                write_stream,
            ) as session:

                await session.initialize()

                # 2. Verify all registered MCP tools.
                tool_result = await session.list_tools()
                tool_names = {
                    tool.name for tool in tool_result.tools
                }

                expected_tools = {
                    "search_restaurants",
                    "get_menu",
                    "add_to_cart",
                    "view_cart",
                    "preview_order",
                    "place_order",
                    "track_order",
                    "cancel_order",
                }

                assert expected_tools.issubset(tool_names)

                print("\nPASS: Authenticated MCP connection")
                print(f"PASS: {len(tool_names)} tools registered")

                # 3. Search vegetarian restaurants in Chennai.
                restaurants_result = await call_tool(
                    session,
                    "search_restaurants",
                    {
                        "city": "Chennai",
                        "veg_only": True,
                        "is_open": True,
                        "limit": 50,
                        "offset": 0,
                    },
                )

                restaurants = restaurants_result["restaurants"]
                assert restaurants, "No matching restaurants found."

                print(
                    f"PASS: Found {len(restaurants)} "
                    "vegetarian restaurants"
                )

                # 4. Find a restaurant with a suitable dish.
                selected_restaurant = None
                selected_dish = None

                for restaurant in restaurants:

                    menu_result = await call_tool(
                        session,
                        "get_menu",
                        {
                            "restaurant_id": str(restaurant["id"]),
                            "veg_type": "veg",
                            "max_price": 500,
                        },
                    )

                    if menu_result.get("found"):
                        dishes = menu_result.get("dishes", [])

                        if dishes:
                            selected_restaurant = restaurant
                            selected_dish = dishes[0]
                            break

                assert selected_dish is not None, (
                    "No vegetarian dish found under ₹500."
                )

                print(
                    "PASS: Menu retrieved - "
                    f"{selected_restaurant['name']}"
                )
                print(
                    f"Selected dish: {selected_dish['name']} "
                    f"(₹{selected_dish['price']})"
                )

                # 5. Add the dish to the cart.
                cart = await call_tool(
                    session,
                    "add_to_cart",
                    {
                        "dish_id": str(selected_dish["id"]),
                        "quantity": 1,
                    },
                )

                assert cart["items"], "Dish was not added."

                print("PASS: Dish added to cart")

                # 6. Verify the active cart.
                viewed_cart = await call_tool(
                    session,
                    "view_cart",
                )

                assert viewed_cart["items"]
                assert viewed_cart["total"] > 0

                print(
                    "PASS: Cart verified - "
                    f"Total ₹{viewed_cart['total']}"
                )

                # 7. Generate an order confirmation.
                preview = await call_tool(
                    session,
                    "preview_order",
                )

                confirmation_id = preview["confirmation_id"]

                assert confirmation_id
                print("PASS: Order preview generated")

                # 8. Verify that an invalid confirmation is rejected.
                invalid_rejected = False

                try:
                    await call_tool(
                        session,
                        "place_order",
                        {
                            "confirmation_id": (
                                "invalid-" + str(uuid.uuid4())
                            ),
                        },
                    )
                except RuntimeError:
                    invalid_rejected = True

                assert invalid_rejected, (
                    "Invalid confirmation ID was accepted!"
                )

                print("PASS: Invalid confirmation rejected")

                # 9. Place the order with the valid confirmation.
                order = await call_tool(
                    session,
                    "place_order",
                    {
                        "confirmation_id": confirmation_id,
                        "confirm_large_order": False,
                    },
                )

                order_id = order["id"]

                assert order_id
                print(f"PASS: Order placed - ID {order_id}")

                # 10. Track the newly placed order.
                tracked_order = await call_tool(
                    session,
                    "track_order",
                    {"order_id": order_id},
                )

                assert tracked_order["id"] == order_id

                print(
                    "PASS: Order tracked - "
                    f"Status: {tracked_order['status']}"
                )

                # 11. Cancel the order while it is eligible.
                cancelled_order = await call_tool(
                    session,
                    "cancel_order",
                    {"order_id": order_id},
                )

                assert cancelled_order["id"] == order_id
                assert cancelled_order["status"] == "cancelled"

                print("PASS: Order cancellation")

                print("\nALL MCP ORDERING FLOW CHECKS PASSED!")


if __name__ == "__main__":
    asyncio.run(main())
