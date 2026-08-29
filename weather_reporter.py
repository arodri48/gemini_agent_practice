import json
from dotenv import load_dotenv
from google import genai
from google.genai import types

load_dotenv()

client = genai.Client()

def get_weather(location: str) -> str:
    """Gets the current weather for a given location."""
    # Notice how we just return a simple string here!
    return f"The weather in {location} is 72 deg F and sunny."

# No need to map functions to strings, just put the function in a list!
tools = [get_weather]

# Using the Chats API is easiest for tools, as it remembers the conversation
chat = client.chats.create(
    model="gemini-3.7-flash", # Or whichever model you are targeting
    config=types.GenerateContentConfig(
        tools=tools,
        temperature=0.0,
    )
)

user_input = "Do I need an umbrella in Buffalo today?"
print(f"User: {user_input}\n")

# Send the initial message
response = chat.send_message(user_input)

# The Agentic Loop
while response.function_calls:
    for tool_call in response.function_calls:
        print(f"Agent requested tool: {tool_call.name} with args: {tool_call.args}")
        
        # 1. Match the requested name to our Python function
        if tool_call.name == "get_weather":
            # 2. Execute the function with the arguments provided by the model
            api_response = get_weather(**tool_call.args)
            print(f"Tool execution result: {api_response}\n")
            
            # 3. Format the result back into a Part object
            function_response_part = types.Part.from_function_response(
                name=tool_call.name,
                response={"result": api_response} 
            )
            
            # 4. Send the result back to the model to continue the loop
            response = chat.send_message(function_response_part)

print("Final response:")
print(response.text)