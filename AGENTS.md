# Agent Guidance: Gemini Agent Practice

Welcome to the **gemini_agent_practice** repository. This document provides essential context, architectural patterns, and execution guidelines for AI coding agents working within this workspace.

---

## 1. Overview & Purpose

This repository contains focused Python scripts demonstrating agentic workflows, multi-turn reasoning, and function calling (tool use) using the **Google GenAI SDK** (`google-genai`).

Key concepts implemented:
- Tool definition and registration using native Python type annotations and docstrings.
- Multi-step iterative execution loops (`while response.function_calls:`).
- Disabling automatic client-side tool execution to maintain explicit control over tool execution and logging.
- Structured tool responses and self-correcting error handling.

---

## 2. Environment & Dependencies

- **Python Version**: Python 3.12+
- **Virtual Environment**: `.venv` in workspace root.
  - To activate: `source .venv/bin/activate`
  - Direct interpreter path: `.venv/bin/python`
- **Core Packages**:
  - `google-genai` (Google GenAI Python SDK)
  - `python-dotenv` (Loads `GEMINI_API_KEY` from `.env`)
- **Configuration**:
  - `GEMINI_API_KEY` must be configured in `.env`.
  - Default model: `gemini-3.7-flash`.

---

## 3. Project Structure

```
.
├── .env                       # Environment variables (GEMINI_API_KEY)
├── .venv/                     # Python virtual environment
├── AGENTS.md                  # Context and guidelines for AI agents
├── app.py                     # Minimal baseline generate_content example
├── weather_reporter.py        # Weather query agent using Chats API & tool calling
├── calculator_agent.py        # Multi-step math solver forbidding mental math
├── file_analyst_agent.py      # Exploratory file system agent with error recovery
├── ecommerce_manger_agent.py  # Human-in-the-loop (HITL) return & refund manager agent
└── dummy_folder/              # Local fixture directory used for testing
    ├── notes.txt              # Text file containing hidden secret message
    ├── data.csv               # Sample structured tabular data
    └── image.png              # Placeholder binary asset
```

---

## 4. Architectural Patterns & Best Practices

### A. Google GenAI SDK Usage
Always use the official `google-genai` SDK:
```python
from google import genai
from google.genai import types

client = genai.Client()
```

### B. Manual Agentic Tool Execution Loop
By default, the Google GenAI SDK automatically resolves Python functions passed to `tools`. When implementing explicit agentic loops with visibility and step control, **disable automatic function calling**:

```python
chat = client.chats.create(
    model="gemini-3.7-flash",
    config=types.GenerateContentConfig(
        tools=tools,
        temperature=0.0,
        automatic_function_calling=types.AutomaticFunctionCallingConfig(disable=True),
        system_instruction="Your system prompt...",
    ),
)
```

### C. Standard Dispatch & Response Loop
When consuming function calls, follow this standard pattern:
```python
response = chat.send_message(user_input)

while response.function_calls:
    function_response_parts = []
    for tool_call in response.function_calls:
        func = available_tools.get(tool_call.name)
        if func:
            try:
                tool_result = func(**tool_call.args)
                payload = {"result": tool_result}
            except Exception as e:
                payload = {"error": f"{type(e).__name__}: {e}"}

            function_response_parts.append(
                types.Part.from_function_response(
                    name=tool_call.name,
                    response=payload,
                )
            )

    response = chat.send_message(function_response_parts)
```

### D. Error Handling for Tool Calls
Always return errors gracefully in the function response (`{"error": ...}`) rather than letting the script crash. This enables the model to inspect the failure, adjust its parameters, and self-correct on subsequent turns.

### E. Human-in-the-Loop (HITL) Authorization
For critical or high-risk operations (such as refunds, deletions, or external disbursements), agents should support Human-in-the-Loop (HITL) verification:
- Tools can pause execution and prompt a human via standard I/O (e.g., `input()`).
- The returned decision string (`"APPROVED"` vs `"DENIED"`) is piped back into the conversation history, allowing the model to adapt its subsequent path accordingly.

```python
def request_approval(amount: float) -> str:
    """Prompts human operator in terminal for approval."""
    user_input = input(f"Agent requests approval for ${amount:.2f}. Approve? (Y/N): ").strip().upper()
    return "APPROVED" if user_input == "Y" else "DENIED"
```

### F. Multi-Step Dependency Chaining & Conditional Branching
Complex workflows often require enforcing strict prerequisite chains (e.g., `check_order` → `check_policy` → `request_approval` → `issue_refund`):
- **Information Gathering**: The model calls discovery tools first to populate contextual parameters needed for decision making.
- **Conditional Branching**: The agent's subsequent tool selections branch dynamically based on the outcome of previous steps (e.g. executing the action upon `"APPROVED"` vs synthesizing a polite refusal on `"DENIED"` without invoking the action tool).

### G. Dual-Layer Guardrails (Prompt + Stateful Code Enforcement)
To eliminate unauthorized or out-of-order execution, employ a defense-in-depth approach:
1. **Prompt Guardrail**: Define strict, numbered step sequences within the `system_instruction`.
2. **Stateful Code Guardrail**: Track internal authorization state in Python memory. If an action tool (like `issue_refund`) is called without prior approval, raise an exception or return an error payload to block execution at the code level:

```python
is_approved = False

def issue_refund(order_id: str, amount: float) -> str:
    global is_approved
    if amount > 500 and not is_approved:
        raise PermissionError(f"Cannot issue refund for {order_id} without manager approval.")
    return f"Processed refund for {order_id}."
```

---

## 5. Running Scripts

Always execute scripts using the local virtual environment:
```bash
# Using activated environment
source .venv/bin/activate
python <script_name>.py

# Or directly invoking the venv python binary
.venv/bin/python <script_name>.py
```
