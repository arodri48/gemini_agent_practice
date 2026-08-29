import os
from pathlib import Path
from dotenv import load_dotenv
from google import genai
from google.genai import types

load_dotenv()

client = genai.Client()

# Ensure dummy folder and files exist
DUMMY_DIR = Path("./dummy_folder")
DUMMY_DIR.mkdir(exist_ok=True)

(DUMMY_DIR / "notes.txt").write_text(
    "The secret code is GEMINI-AGENT-9942. You found the hidden message!"
)
(DUMMY_DIR / "data.csv").write_text("id,item,quantity\n1,apple,15\n2,banana,30\n3,orange,25\n")
(DUMMY_DIR / "image.png").write_text("PNG placeholder content\n")


# --- Define Tools ---
def list_directory(path: str) -> list[str]:
    """Returns a list of filenames in a given folder path."""
    target_path = Path(path)
    if not target_path.exists():
        raise FileNotFoundError(f"Directory not found: '{path}'")
    if not target_path.is_dir():
        raise NotADirectoryError(f"Path is not a directory: '{path}'")
    return os.listdir(target_path)


def read_file(filename: str) -> str:
    """Returns the text content of a specific file."""
    target_path = Path(filename)

    # Check direct path first, then check inside dummy_folder if not found directly
    if not target_path.exists():
        fallback_path = DUMMY_DIR / filename
        if fallback_path.exists():
            target_path = fallback_path
        else:
            raise FileNotFoundError(f"File not found: '{filename}'")

    with open(target_path, "r", encoding="utf-8") as f:
        return f.read()


# List of tool functions available to the model
tools = [list_directory, read_file]

# Mapping tool names to their respective Python functions
available_tools = {
    "list_directory": list_directory,
    "read_file": read_file,
}

# Create chat session with tools and instructions
chat = client.chats.create(
    model="gemini-3.7-flash",
    config=types.GenerateContentConfig(
        tools=tools,
        temperature=0.0,
        automatic_function_calling=types.AutomaticFunctionCallingConfig(disable=True),
        system_instruction=(
            "You are a file analyst agent that explores the local file system. "
            "You cannot guess file names or their contents ahead of time. "
            "You MUST use list_directory to inspect directory contents and read_file to inspect files. "
            "If a tool call returns an error indicating a file was not found, analyze the directory listing and self-correct."
        ),
    ),
)

user_input = "What is the secret message hidden in the text file inside the './dummy_folder' directory?"
print(f"User: {user_input}\n")

# Send the initial message to the model
response = chat.send_message(user_input)

# Agentic tool execution loop with error handling
while response.function_calls:
    function_response_parts = []
    for tool_call in response.function_calls:
        print(f"Agent requested tool: {tool_call.name} with args: {tool_call.args}")

        if tool_call.name in available_tools:
            tool_func = available_tools[tool_call.name]
            try:
                # Execute tool function
                tool_result = tool_func(**tool_call.args)
                print(f"Tool execution result: {tool_result}\n")
                payload = {"result": tool_result}
            except FileNotFoundError as e:
                # Catch FileNotFoundError and return structured error to allow self-correction
                error_msg = f"FileNotFoundError: {e}"
                print(f"Tool execution error (FileNotFoundError): {error_msg}\n")
                payload = {"error": error_msg}
            except Exception as e:
                error_msg = f"{type(e).__name__}: {e}"
                print(f"Tool execution error: {error_msg}\n")
                payload = {"error": error_msg}

            # Format the response back into a Part object
            function_response_parts.append(
                types.Part.from_function_response(
                    name=tool_call.name,
                    response=payload,
                )
            )

    # Send the tool execution results back to the model to continue the loop
    response = chat.send_message(function_response_parts)

print("Final response:")
print(response.text)
