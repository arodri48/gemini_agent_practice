# Agent Guidance: Gemini Agent Practice

Welcome to **gemini_agent_practice**. This workspace demonstrates single-agent and multi-agent workflows using the **Google GenAI SDK** (`google-genai`).

This document serves as the high-level entry point following the **progressive disclosure pattern**. For deep dives, refer to the modular guides in the [`agent_docs/`](./agent_docs/) directory.

---

## 1. Quickstart & Execution

```bash
# Activate virtual environment
source .venv/bin/activate

# Run any agent script
python calculator_agent.py
python file_analyst_agent.py
python ecommerce_manger_agent.py
python copywriter_editor_agent.py
```

- **Runtime**: Python 3.12+ in `.venv/`
- **SDK**: `google-genai` (v1.x SDK with `google.genai.types`)
- **Config**: `GEMINI_API_KEY` loaded via `python-dotenv` from `.env`
- **Default Model**: `gemini-3.7-flash`

---

## 2. Repository Index

| File | Type | Pattern & Role |
| :--- | :--- | :--- |
| [`app.py`](./app.py) | Baseline | Minimal `client.models.generate_content` example. |
| [`weather_reporter.py`](./weather_reporter.py) | Single-Agent | Chats API with basic tool calling. |
| [`calculator_agent.py`](./calculator_agent.py) | Single-Agent | Multi-step arithmetic solver with mental math strictly forbidden. |
| [`file_analyst_agent.py`](./file_analyst_agent.py) | Single-Agent | Environment explorer with error recovery and self-correction. |
| [`ecommerce_manger_agent.py`](./ecommerce_manger_agent.py) | Single-Agent | Human-in-the-loop (HITL) return manager with dual-layer guardrails. |
| [`copywriter_editor_agent.py`](./copywriter_editor_agent.py) | Multi-Agent | Peer review loop (Creative Writer $\leftrightarrow$ Structured Gatekeeper Editor). |
| [`dummy_folder/`](./dummy_folder/) | Fixtures | Local test files (`notes.txt`, `data.csv`, `image.png`). |

---

## 3. Core Architecture at a Glance

### A. Manual Function Calling Loop (Single-Agent)
Disable client-side automatic execution to maintain control over loop observability and security checks:
```python
chat = client.chats.create(
    model="gemini-3.7-flash",
    config=types.GenerateContentConfig(
        tools=tools,
        temperature=0.0,
        automatic_function_calling=types.AutomaticFunctionCallingConfig(disable=True),
        system_instruction="Strict system instructions...",
    ),
)
```

### B. Structured Outputs (Multi-Agent Gatekeepers)
Use Pydantic models with `response_schema` and `response_mime_type="application/json"` for deterministic evaluation:
```python
class EditorReview(BaseModel):
    is_approved: bool
    feedback: str
```

---

## 4. In-Depth Documentation (`agent_docs/`)

Explore detailed architectural breakdowns and pattern guides:

1. 📖 **[Single-Agent Patterns & Workflows](./agent_docs/single_agent_patterns.md)**
   - Dispatch loops, error recovery, Human-in-the-Loop (HITL), and dual-layer guardrails.
2. 👥 **[Multi-Agent Systems & Orchestration](./agent_docs/multi_agent_systems.md)**
   - Topologies (Peer Review, Pipeline, Manager-Worker), sub-agents as tools, and orchestrator loops.
3. 📐 **[Architecture & Principles](./agent_docs/architecture_and_principles.md)**
   - Core principles, Single vs. Multi-agent decision matrix, and a step-by-step agent creation blueprint.
