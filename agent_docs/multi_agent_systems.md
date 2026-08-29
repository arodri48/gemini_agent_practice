# Multi-Agent Systems & Orchestration

As agentic tasks scale in complexity, single-agent architectures with dozens of tools suffer from **context pollution**—models lose track of instructions, confuse tool schemas, or prematurely conclude tasks. Multi-agent systems decompose complex goals into focused, hyper-specialized agents coordinated by a controller.

---

## 1. Multi-Agent Topologies

| Topology | Mechanics | Best Suited For |
| :--- | :--- | :--- |
| **Peer Review / Debate** | Two agents with contrasting objectives (e.g., Writer $\leftrightarrow$ Strict Editor) iteratively refine outputs until consensus. | High-stakes quality assurance, compliance checks, creative writing. |
| **Sequential Pipeline** | Output of Agent A feeds Agent B, then Agent C ($A \rightarrow B \rightarrow C$). | Linear data transformation, ETL pipelines, research $\rightarrow$ summary $\rightarrow$ report. |
| **Manager-Worker (Hierarchical)** | Central coordinator plans, delegates sub-tasks to specialized worker agents, and synthesizes results. | Broad, open-ended tasks with dynamic sub-tasks and branching paths. |

---

## 2. Peer Review Architecture (The Writer & Strict Editor)

Used in: [`copywriter_editor_agent.py`](../copywriter_editor_agent.py)

```mermaid
flowchart TD
    Start([User Request]) --> Orch[Python Orchestrator Loop]
    Orch -->|Prompt + Previous Feedback| Writer[Writer Agent\nCreative Role\nTemp = 0.7]
    Writer -->|Draft Output| Editor[Editor Agent\nGatekeeper Role\nTemp = 0.0]
    Editor -->|Structured JSON Review| Check{is_approved == True?}
    Check -->|Yes| Done([Final Approved Output])
    Check -->|No & Iter < Max| Orch
    Check -->|No & Iter >= Max| Fallback([Fallback / Alert])
```

---

## 3. Sub-Agents as Python Functions

The cleanest design pattern in the Google GenAI SDK wraps specialized agents inside standard Python functions. To the orchestrator or parent agent, calling a sub-agent is identical to calling any regular function.

```python
def specialized_research_agent(topic: str) -> str:
    """Invokes an independent Gemini session with dedicated tools and system prompt."""
    client = genai.Client()
    response = client.models.generate_content(
        model="gemini-3.7-flash",
        contents=f"Perform in-depth research on: {topic}",
        config=types.GenerateContentConfig(
            system_instruction="You are a strict research specialist...",
            temperature=0.2,
        ),
    )
    return response.text
```

---

## 4. Structured Output Gatekeepers with Pydantic

To enable deterministic branching in multi-agent loops, gatekeeper/editor agents should output strictly validated JSON schemas rather than unstructured natural text.

```python
from pydantic import BaseModel
from google.genai import types

class EditorReview(BaseModel):
    is_approved: bool
    feedback: str

config = types.GenerateContentConfig(
    system_instruction="Evaluate against Rule 1, 2, and 3...",
    response_mime_type="application/json",
    response_schema=EditorReview,
    temperature=0.0,
)
```

---

## 5. Python Orchestrator Engineering

The orchestrator code maintains runtime safety, bounds loops, and tracks state:

1. **Iteration Safeguards**: Always enforce `max_iterations` to prevent infinite feedback loops.
2. **Context Passing**: Feed previous critiques directly into the next prompt without carrying over stale conversational state.
3. **Deterministic Fallbacks**: Define explicit behavior when consensus cannot be reached within allocated iterations.
