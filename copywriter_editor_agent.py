import json
from dotenv import load_dotenv
from google import genai
from google.genai import types
from pydantic import BaseModel

load_dotenv()

client = genai.Client()


# --- Pydantic Schema for Structured Output ---
class EditorReview(BaseModel):
    is_approved: bool
    feedback: str


# --- Agent 1: Writer Agent (The Creative Engine) ---
def writer_agent(instructions: str, previous_feedback: str | None = None) -> str:
    """Drafts marketing copy based on instructions and previous editor feedback."""
    system_prompt = (
        "You are an expert marketing copywriter specializing in high-converting social media posts. "
        "Your goal is to craft punchy, engaging, and memorable copy."
    )

    if previous_feedback:
        prompt = (
            f"Original Instructions: {instructions}\n\n"
            f"PREVIOUS DRAFT REJECTED BY EDITOR.\n"
            f"Editor Feedback to fix:\n{previous_feedback}\n\n"
            "Please rewrite the social media post strictly addressing all the editor's critiques while keeping it engaging."
        )
    else:
        prompt = (
            f"Instructions: {instructions}\n\n"
            "Write a first draft for this social media post."
        )

    response = client.models.generate_content(
        model="gemini-3.7-flash",
        contents=prompt,
        config=types.GenerateContentConfig(
            system_instruction=system_prompt,
            temperature=0.7,
        ),
    )

    return response.text.strip()


# --- Agent 2: Editor Agent (The Strict Gatekeeper) ---
def editor_agent(draft: str) -> dict:
    """Critiques the draft against strict brand editorial rules and returns structured feedback."""
    system_prompt = (
        "You are a strict, meticulous brand editor. You evaluate social media copy against 3 mandatory rules:\n"
        "1. Must contain the exact hashtag #QuantumBeans.\n"
        "2. Must NOT contain the word 'tired' (in any case, e.g., tired, Tired, TIRED).\n"
        "3. Must consist of EXACTLY 3 sentences (count periods/exclamation marks/question marks separating complete thoughts).\n\n"
        "Review the draft carefully. If ALL 3 rules are met, set is_approved to True with confirmation feedback. "
        "If ANY rule is violated, set is_approved to False and provide clear, actionable feedback specifying exactly which rules failed."
    )

    prompt = f"Draft to evaluate:\n\"\"\"\n{draft}\n\"\"\""

    response = client.models.generate_content(
        model="gemini-3.7-flash",
        contents=prompt,
        config=types.GenerateContentConfig(
            system_instruction=system_prompt,
            temperature=0.0,
            response_mime_type="application/json",
            response_schema=EditorReview,
        ),
    )

    return json.loads(response.text)


# --- Orchestrator Loop ---
def run_orchestrator():
    base_instructions = (
        "Write a promotional social media post for a new energy drink called 'Quantum Coffee'. "
        "Highlight hyper-focus and smooth mental energy for busy professionals and students."
    )
    max_iterations = 3
    feedback = None
    final_draft = None

    print("=" * 60)
    print("🚀 Starting Multi-Agent Copywriting & Editing System")
    print("=" * 60)
    print(f"Goal: {base_instructions}\n")

    for iteration in range(1, max_iterations + 1):
        print(f"--- Iteration {iteration} of {max_iterations} ---")

        # Step 1: Creative Writer drafts copy
        print("✍️  Writer Agent drafting copy...")
        current_draft = writer_agent(base_instructions, previous_feedback=feedback)
        print(f"Draft:\n{current_draft}\n")

        # Step 2: Strict Editor evaluates copy
        print("🔍 Editor Agent evaluating draft...")
        review = editor_agent(current_draft)
        is_approved = review.get("is_approved", False)
        feedback = review.get("feedback", "")

        print(f"Status: {'✅ APPROVED' if is_approved else '❌ REJECTED'}")
        print(f"Feedback: {feedback}\n")

        # Step 3: Branch based on Editor decision
        if is_approved:
            final_draft = current_draft
            print("=" * 60)
            print("🎉 Final Approved Post Ready for Publication:")
            print("=" * 60)
            print(final_draft)
            return

    # Safety fallback if max iterations reached without approval
    print("⚠️ Max iterations reached without unanimous approval. Latest draft:")
    print(current_draft)


if __name__ == "__main__":
    run_orchestrator()
