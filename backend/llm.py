"""
FixIT AI — llm.py
Generate AI resolution suggestions using GPT-4o-mini based on similar incidents context.
"""

import os
from openai import OpenAI
from dotenv import load_dotenv

load_dotenv(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), ".env"))

client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))

_MAX_FIELD = 150


def _trim(text: str, n: int = _MAX_FIELD) -> str:
    """Truncate text to n characters to keep prompt compact."""
    text = str(text).strip()
    return text[:n] + "\u2026" if len(text) > n else text


def build_context(similar_incidents: list) -> str:
    """Build a compact context string from the top similar incidents."""
    if not similar_incidents:
        return "No similar past incidents found."

    context_parts = []
    for i, inc in enumerate(similar_incidents, 1):
        fix = _trim(inc['resolution_notes']) if inc.get('resolution_notes') else "None"
        context_parts.append(
            f"#{i} [{inc['similarity_score']}%] {inc['application_name']} / {inc['failed_step']}\n"
            f"  Issue: {_trim(inc['issue_description'])}\n"
            f"  Fix: {fix}"
        )
    return "\n\n".join(context_parts)


def generate_suggestion(query_description: str, similar_incidents: list, application_name: str = "", failed_step: str = "") -> str:
    """
    Generate an AI-powered resolution suggestion using GPT-4o-mini.
    
    Args:
        query_description: The new incident description from the user.
        similar_incidents: Top similar incidents returned by search.
        application_name: The application name for the new incident.
        failed_step: The failed step for the new incident.
    
    Returns:
        AI-generated suggestion string.
    """
    context = build_context(similar_incidents)

    system_prompt = (
        "You are FixIT AI, a senior IT support engineer. "
        "Reply with a SHORT fix — 3-5 bullet points only. "
        "Format: • Likely cause  • Fix steps (numbered)  • One prevention tip. "
        "No lengthy explanations. If unsure, say so in one line."
    )

    user_prompt = (
        f"Incident: {application_name} | {failed_step}\n"
        f"Description: {_trim(query_description, 200)}\n\n"
        f"Similar past fixes:\n{context}\n\nSuggest the fix:"
    )

    try:
        response = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt}
            ],
            temperature=0.2,
            max_tokens=300
        )
        return response.choices[0].message.content.strip()
    except Exception as e:
        print(f"[FixIT AI] LLM error: {e}")
        return f"⚠️ Unable to generate AI suggestion at this time. Error: {str(e)}"
