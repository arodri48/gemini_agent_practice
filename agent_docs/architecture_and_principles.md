# Architecture & Principles for Agentic Systems

This guide establishes the architectural principles and design standards for developing robust, scalable agentic workflows in Python using the Google GenAI SDK.

---

## 1. Core Architectural Principles

### 1. Single Responsibility Principle (SRP)
- Keep agents small, specialized, and domain-focused.
- Avoid building "monolith agents" with dozens of disparate tools.
- When an agent exceeds 4–5 unrelated tools, split it into specialized sub-agents.

### 2. Explicit Control Over Implicit Magic
- Disable SDK auto-execution (`AutomaticFunctionCallingConfig(disable=True)`) when building observable, auditable multi-step loops.
- Maintain full visibility over function inputs, execution latency, and error states.

### 3. Dual-Layer Defense-in-Depth
- **Layer 1 (Prompt Instruction)**: Guides the model on the intended sequence and expected conditions.
- **Layer 2 (Code Verification)**: Enforces permissions, parameter limits, and authorization states in Python code. Never assume prompt obedience for sensitive actions.

### 4. Structured Output for Inter-Agent Contracts
- Use Pydantic schemas and `response_schema` for any agent whose output drives conditional logic.
- Natural text should be reserved for human communication, not control-flow routing.

### 5. Resilient Error Propagation
- Never let tool runtime exceptions crash the agent process.
- Return caught exceptions as structured dictionary payloads (`{"error": ...}`) so the model can inspect errors and self-correct.

---

## 2. Decision Framework: Single-Agent vs. Multi-Agent

```mermaid
graph TD
    Start{What is the task scope?}
    Start -->|Single domain, linear tool execution| Single[Single Agent with Tool Loop]
    Start -->|Adversarial checks or quality review| MultiPeer[Multi-Agent Peer Review]
    Start -->|Multi-stage data transformation| MultiSeq[Sequential Pipeline]
    Start -->|Complex decomposition with delegation| MultiHier[Manager-Worker System]
```

| Criterion | Choose Single-Agent | Choose Multi-Agent |
| :--- | :--- | :--- |
| **Tool Count** | 1 – 5 tightly related tools | > 5 tools or multi-domain tools |
| **Verification** | Simple tool return validation | Strict rules requiring dedicated evaluation |
| **Context Window** | Short to medium conversation history | Risk of context pollution across stages |
| **Latency / Cost** | Minimal token round-trips | Multiple model invocations per turn |

---

## 3. Blueprint: Building a New Agent Workflow

Follow this step-by-step checklist when introducing new agents to this workspace:

1. **Define Tool Signatures**:
   - Write standard Python functions with descriptive type annotations and clear docstrings.
2. **Configure Client & Chat**:
   - Initialize `genai.Client()`.
   - Specify `system_instruction`, tools list, and temperature (`0.0` for deterministic tasks, `0.7` for creative tasks).
   - Set `automatic_function_calling=types.AutomaticFunctionCallingConfig(disable=True)` for manual loops.
3. **Implement the Agentic While Loop**:
   - Loop on `response.function_calls`.
   - Dispatch tool calls through an `available_tools` mapping.
   - Wrap tool calls in `try...except` blocks and format responses with `types.Part.from_function_response`.
4. **Enforce Safety & Loop Bounds**:
   - Include `max_iterations` safety valves in orchestrator loops.
   - Add state checks for restricted operations.
5. **Document in `AGENTS.md` and `agent_docs/`**:
   - Keep entry-point docs clean and link to detailed modules.
