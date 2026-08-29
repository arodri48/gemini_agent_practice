from dotenv import load_dotenv
from google import genai
from google.genai import types

load_dotenv()

client = genai.Client()


def add(a: float, b: float) -> float:
    """Adds two numbers together."""
    return a + b


def subtract(a: float, b: float) -> float:
    """Subtracts the second number from the first number (a - b)."""
    return a - b


def multiply(a: float, b: float) -> float:
    """Multiplies two numbers together."""
    return a * b


# List of tool functions available to the model
tools = [add, subtract, multiply]

# Mapping tool names to their respective Python functions
available_tools = {
    "add": add,
    "subtract": subtract,
    "multiply": multiply,
}

# Create chat session with tools, disabling automatic SDK function execution so the while-loop handles them
chat = client.chats.create(
    model="gemini-3.7-flash",
    config=types.GenerateContentConfig(
        tools=tools,
        temperature=0.0,
        automatic_function_calling=types.AutomaticFunctionCallingConfig(disable=True),
        system_instruction=(
            "You are a calculator assistant. You are strictly forbidden from doing any math or arithmetic calculations on your own. "
            "You MUST use the provided tools (add, subtract, multiply) for all calculations, no matter how simple. "
            "Execute tool calls step-by-step to arrive at the final answer."
        ),
    ),
)

user_input = (
    "If I have 15 apples, buy 4 times that amount, and then give 12 away, "
    "how many do I have left?"
)
print(f"User: {user_input}\n")

# Send the initial message to the model
response = chat.send_message(user_input)

# Agentic tool execution loop: handles multiple consecutive tool calls
while response.function_calls:
    function_response_parts = []
    for tool_call in response.function_calls:
        print(f"Agent requested tool: {tool_call.name} with args: {tool_call.args}")

        # Match requested name to Python function and execute
        if tool_call.name in available_tools:
            tool_func = available_tools[tool_call.name]
            tool_result = tool_func(**tool_call.args)
            print(f"Tool execution result: {tool_result}\n")

            # Format the result back into a Part object
            function_response_parts.append(
                types.Part.from_function_response(
                    name=tool_call.name,
                    response={"result": tool_result},
                )
            )

    # Send the tool execution result(s) back to the model to continue the loop
    response = chat.send_message(function_response_parts)

print("Final response:")
print(response.text)
