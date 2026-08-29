# Single-Agent Patterns & Workflows

Single-agent systems leverage iterative function calling to interact with tools, explore dynamic environments, and recover from runtime failures. This document outlines the core patterns and implementation details used in this repository.

---

## 1. Manual Tool Execution Loop

By default, the Google GenAI SDK automatically resolves Python callables passed to `tools`. To retain explicit control over execution logging, step limits, security checks, and intermediate state, disable automatic tool calling:

```python
from google import genai
from google.genai import types

client = genai.Client()

chat = client.chats.create(
    model="gemini-3.7-flash",
    config=types.GenerateContentConfig(
        tools=[tool_a, tool_b],
        temperature=0.0,
        automatic_function_calling=types.AutomaticFunctionCallingConfig(disable=True),
        system_instruction="Strict instructions...",
    ),
)
```

### The Standard Dispatch Loop
```python
response = chat.send_message(user_prompt)

while response.function_calls:
    function_responses = []
    for tool_call in response.function_calls:
        func = available_tools.get(tool_call.name)
        if func:
            try:
                result = func(**tool_call.args)
                payload = {"result": result}
            except Exception as exc:
                payload = {"error": f"{type(exc).__name__}: {exc}"}

            function_responses.append(
                types.Part.from_function_response(
                    name=tool_call.name,
                    response=payload,
                )
            )

    response = chat.send_message(function_responses)

print("Final response:", response.text)
```

---

## 2. Dynamic Tool Calling & Multi-Step Reasoning

Used in: [`calculator_agent.py`](../calculator_agent.py)

When tasks require strict determinism (e.g. arithmetic, string processing), the agent is instructed to offload calculation to dedicated tools rather than attempting mental computation.

```mermaid
sequenceDiagram
    autonumber
    actor User
    participant Model as Gemini Agent
    participant Loop as Python Runtime
    participant Tools as Math Tools

    User->>Model: "15 apples, buy 4x, give 12 away"
    Model->>Loop: multiply(15, 4)
    Loop->>Tools: multiply(15, 4)
    Tools-->>Loop: 60.0
    Loop->>Model: FunctionResponse: 60.0
    Model->>Loop: subtract(60, 12)
    Loop->>Tools: subtract(60, 12)
    Tools-->>Loop: 48.0
    Loop->>Model: FunctionResponse: 48.0
    Model-->>User: "You have 48 apples left."
```

---

## 3. Environment Exploration & Self-Correction

Used in: [`file_analyst_agent.py`](../file_analyst_agent.py)

Agents operating in unfamiliar environments must inspect their context first (e.g., listing folders) before acting on specific resources.

### Resilient Error Recovery
Never allow tool exceptions to crash the application process. Catch errors and wrap them in structured payloads so the model can inspect the failure and self-correct:

```python
try:
    result = read_file(filename)
    payload = {"result": result}
except FileNotFoundError as err:
    # Model receives this error and can re-list directory or fix path
    payload = {"error": f"FileNotFoundError: {err}"}
```

---

## 4. Human-in-the-Loop (HITL) Authorization

Used in: [`ecommerce_manger_agent.py`](../ecommerce_manger_agent.py)

For high-consequence operations (refunds, destructive writes, data exports), execution pauses to prompt human operators:

```python
def request_approval(amount: float) -> str:
    """Pauses execution and prompts operator via standard input."""
    decision = input(f"Approve ${amount:.2f}? (Y/N): ").strip().upper()
    return "APPROVED" if decision == "Y" else "DENIED"
```

---

## 5. Dual-Layer Guardrails

Relying solely on system prompts for policy enforcement creates vulnerabilities. Dual-layer guardrails combine prompt instructions with stateful Python code barriers:

1. **Layer 1 (Prompt Constraint)**: "Step 1: Check order. Step 2: Check policy. Step 3: Request approval if > $500. Step 4: Issue refund only if approved."
2. **Layer 2 (Code Constraint)**: Internal state enforcement in Python prevents unauthorized tool calls even if the model attempts them.

```python
is_approved = False

def issue_refund(order_id: str, amount: float) -> str:
    global is_approved
    if amount > 500 and not is_approved:
        raise PermissionError("Forbidden: Manager approval required before issuing refund.")
    return f"Refund of ${amount:.2f} processed."
```
