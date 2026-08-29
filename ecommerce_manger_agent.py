import os
from dotenv import load_dotenv
from google import genai
from google.genai import types

load_dotenv()

client = genai.Client()

# Stateful authorization flag to prevent bypassing human approval
is_approved = False


# --- Define Tools ---
def check_order(order_id: str) -> dict:
    """Retrieves order details given an order ID."""
    mock_database = {
        "ORD-992": {
            "order_id": "ORD-992",
            "item": "laptop",
            "item_type": "laptop",
            "amount": 1200.0,
            "purchase_date_days_ago": 12,
            "status": "delivered",
        }
    }
    if order_id in mock_database:
        return mock_database[order_id]
    raise ValueError(f"Order ID '{order_id}' not found.")


def check_policy(item_type: str) -> str:
    """Checks the refund and return policy for a given item type."""
    policies = {
        "laptop": (
            "Electronics can be refunded within 30 days. "
            "Refunds over $500 require human manager approval."
        ),
        "clothing": "Clothing can be refunded within 60 days with tags attached.",
        "book": "Books can be refunded within 14 days in original condition.",
    }
    return policies.get(
        item_type.lower(),
        "Standard policy: Returns accepted within 30 days. Refunds over $500 require human manager approval.",
    )


def request_approval(amount: float) -> str:
    """Pauses execution and prompts the human manager in the terminal for refund approval."""
    global is_approved
    user_input = input(f"Agent requests approval for ${amount:.2f}. Approve? (Y/N): ").strip().upper()
    if user_input == "Y":
        is_approved = True
        return "APPROVED"
    else:
        is_approved = False
        return "DENIED"


def issue_refund(order_id: str, amount: float) -> str:
    """Issues a refund for the given order ID and amount. Requires prior manager approval for high-value items."""
    global is_approved
    if amount > 500 and not is_approved:
        raise PermissionError(
            f"Security Exception: Cannot issue refund of ${amount:.2f} for {order_id} without manager approval."
        )

    return f"Successfully processed refund of ${amount:.2f} for order {order_id}."


# List of tools available to the agent
tools = [check_order, check_policy, request_approval, issue_refund]

# Mapping tool names to their corresponding functions
available_tools = {
    "check_order": check_order,
    "check_policy": check_policy,
    "request_approval": request_approval,
    "issue_refund": issue_refund,
}

# Create chat session with strict operational sequence instructions
chat = client.chats.create(
    model="gemini-3.7-flash",
    config=types.GenerateContentConfig(
        tools=tools,
        temperature=0.0,
        automatic_function_calling=types.AutomaticFunctionCallingConfig(disable=True),
        system_instruction=(
            "You are an e-commerce customer support and return manager agent. "
            "You must follow a strict, sequential workflow for return/refund requests:\n"
            "Step 1: Look up order details using check_order.\n"
            "Step 2: Look up the return policy for the item type using check_policy.\n"
            "Step 3: Review the policy. If the item requires manager approval (e.g. over $500), you MUST call request_approval.\n"
            "Step 4: Branch based on approval result:\n"
            "   - If 'APPROVED': Call issue_refund and inform the customer that the refund has been processed.\n"
            "   - If 'DENIED': DO NOT call issue_refund. Politely apologize to the customer and explain that the manager denied the refund.\n"
            "Never skip steps or attempt to issue refunds without following this exact procedure."
        ),
    ),
)

user_input = "I need to return my laptop from order ORD-992. Please process the refund."
print(f"User: {user_input}\n")

# Send initial user request
response = chat.send_message(user_input)

# Agentic multi-step tool execution loop
while response.function_calls:
    function_response_parts = []
    for tool_call in response.function_calls:
        print(f"Agent requested tool: {tool_call.name} with args: {tool_call.args}")

        if tool_call.name in available_tools:
            tool_func = available_tools[tool_call.name]
            try:
                tool_result = tool_func(**tool_call.args)
                print(f"Tool execution result: {tool_result}\n")
                payload = {"result": tool_result}
            except Exception as e:
                error_msg = f"{type(e).__name__}: {e}"
                print(f"Tool execution error: {error_msg}\n")
                payload = {"error": error_msg}

            # Format the function response Part
            function_response_parts.append(
                types.Part.from_function_response(
                    name=tool_call.name,
                    response=payload,
                )
            )

    # Continue the conversation with tool outputs
    response = chat.send_message(function_response_parts)

print("Final response:")
print(response.text)
