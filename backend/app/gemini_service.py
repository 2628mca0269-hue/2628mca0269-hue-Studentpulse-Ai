import json

from fastapi import HTTPException
from google import genai
from google.genai import types

from app.core.config import settings


def _get_client() -> genai.Client:
    if not settings.gemini_api_key or not settings.gemini_api_key.strip():
        raise HTTPException(
            503,
            "Gemini API key is not configured. Set GEMINI_API_KEY in backend/.env and restart the backend.",
        )
    return genai.Client(api_key=settings.gemini_api_key.strip())


def _call_gemini(
    prompt: str,
    system_instruction: str,
    json_mode: bool = False,
    temperature: float = 0.4,
) -> str:
    client = _get_client()
    config = types.GenerateContentConfig(
        system_instruction=system_instruction,
        temperature=temperature,
        response_mime_type="application/json" if json_mode else None,
    )
    try:
        response = client.models.generate_content(
            model=settings.gemini_model,
            contents=prompt,
            config=config,
        )
    except Exception as exc:
        msg = str(exc)
        if "429" in msg or "quota" in msg.lower() or "rate" in msg.lower():
            raise HTTPException(
                429, "Gemini API rate limit reached. Please wait a moment and try again."
            )
        raise HTTPException(502, f"Gemini API request failed: {msg}")

    text = (response.text or "").strip()
    if not text:
        raise HTTPException(502, "Gemini returned an empty response. Please try again.")
    return text


def _parse_json(raw: str) -> dict | list:
    cleaned = raw.strip()
    if cleaned.startswith("```"):
        cleaned = cleaned.split("\n", 1)[-1].rsplit("```", 1)[0].strip()
    try:
        return json.loads(cleaned)
    except json.JSONDecodeError:
        raise HTTPException(502, "Gemini returned invalid JSON. Please try again.")


def explain_skill_gaps(context: dict) -> str:
    system = (
        "You are StudentPulse AI, a practical college career mentor. "
        "All readiness scores and skill gaps were already calculated deterministically by Python. "
        "Do NOT invent or recalculate scores. Explain clearly in concise Markdown."
    )
    prompt = (
        f"Analyze this student's Python-calculated skill-gap report:\n{json.dumps(context, indent=2)}\n\n"
        "Cover:\n"
        "1. Which skills need improvement first (use their exact gap numbers).\n"
        "2. Why those skills matter for their target career goal.\n"
        "3. How their current projects/certifications help or leave evidence gaps.\n"
        "4. The exact first step they should take this week."
    )
    return _call_gemini(prompt, system)


def generate_action_plan_tasks(context: dict, weeks: int = 4) -> list[dict]:
    system = (
        "You are StudentPulse AI. Generate a realistic, actionable weekly study plan "
        "strictly targeting the student's real skill gaps. "
        "Return ONLY a JSON array of 4 to 8 task objects."
    )
    prompt = (
        f"Student context:\n{json.dumps(context, indent=2)}\n\n"
        f"Create a {weeks}-week improvement roadmap. Return a JSON array where each item has EXACT keys:\n"
        '- "title": short actionable task (max 120 chars)\n'
        '- "description": specific topics, practice exercise, or mini-project milestone\n'
        '- "skill_name": exact skill name from the student\'s gaps\n'
        '- "priority": "high", "medium", or "low"\n'
        f'- "week_number": integer from 1 to {weeks}'
    )
    parsed = _parse_json(_call_gemini(prompt, system, json_mode=True))
    if not isinstance(parsed, list):
        raise HTTPException(502, "Unexpected action plan format from Gemini.")
    return parsed


def recommend_careers(context: dict) -> str:
    system = (
        "You are StudentPulse AI, a college career advisor. "
        "Keep the student's selected career goal as the primary reference. "
        "Suggest 3 relevant adjacent or target career paths based strictly on their skills, projects, and certifications."
    )
    prompt = (
        f"Student profile and evidence:\n{json.dumps(context, indent=2)}\n\n"
        "Give a concise Markdown breakdown of:\n"
        "- Fit for their primary selected career goal.\n"
        "- 2–3 closely aligned roles they could also target and why each fits.\n"
        "- One practical project idea that strengthens both."
    )
    return _call_gemini(prompt, system)


def generate_interview_question(
    role: str, difficulty: str, question_type: str, student_skills: dict[str, int]
) -> str:
    system = (
        "You are a technical interviewer for college campus placements. "
        "Return ONLY ONE clear, realistic interview question with no preamble, no answer, and no numbering."
    )
    prompt = (
        f"Target role: {role}\n"
        f"Difficulty: {difficulty}\n"
        f"Question type: {question_type}\n"
        f"Student's current skills: {json.dumps(student_skills)}\n\n"
        "Generate one focused interview question appropriate for this role and difficulty."
    )
    return _call_gemini(prompt, system, temperature=0.7)


def evaluate_interview_answer(
    role: str, difficulty: str, question_type: str, question: str, answer: str
) -> dict:
    system = (
        "You are a fair, constructive technical interviewer evaluating a student's answer. "
        "Return ONLY a JSON object."
    )
    prompt = (
        f"Role: {role} | Difficulty: {difficulty} | Type: {question_type}\n"
        f"Question: {question}\n"
        f"Student's answer: {answer}\n\n"
        "Return a JSON object with EXACT keys:\n"
        '- "score": integer 0 to 100\n'
        '- "conceptual_correctness": brief evaluation\n'
        '- "missing_points": array of short strings (empty if none)\n'
        '- "clarity": brief evaluation\n'
        '- "suggested_improvements": brief actionable tip\n'
        '- "sample_improved_answer": concise strong model answer'
    )
    parsed = _parse_json(_call_gemini(prompt, system, json_mode=True, temperature=0.3))
    if not isinstance(parsed, dict) or "score" not in parsed:
        raise HTTPException(502, "Unexpected feedback format from Gemini.")
    parsed["score"] = max(0, min(100, int(parsed["score"])))
    return parsed


def career_assistant_chat(question: str, context: dict) -> str:
    system = (
        "You are StudentPulse AI's career assistant for college students. "
        "Answer using the student's actual profile, skills, gaps, projects, and certifications as context. "
        "Be practical, specific, and concise. Never fabricate scores."
    )
    prompt = (
        f"Student context:\n{json.dumps(context, indent=2)}\n\n"
        f"Student question: {question}"
    )
    return _call_gemini(prompt, system, temperature=0.5)
