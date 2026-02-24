import json
from typing import List

import httpx
from groq import AsyncGroq

from app.config import settings

_groq_client = AsyncGroq(api_key=settings.GROQ_API_KEY) if settings.GROQ_API_KEY else None


def _fallback_questions(skill: str) -> List[str]:
    return [
        f"When did you last use {skill} in a real project, and what was your exact contribution?",
        f"What are the two most common mistakes developers make with {skill}, and how do you avoid them?",
        f"Describe one debugging issue you solved using {skill} and your step-by-step approach.",
        f"If you had to teach {skill} to a fresher in one hour, what 3 concepts would you prioritize?",
    ]


async def fetch_duckduckgo_context(skill: str) -> List[str]:
    query = f"{skill} practical interview questions concepts"
    url = "https://api.duckduckgo.com/"
    params = {
        "q": query,
        "format": "json",
        "no_html": 1,
        "no_redirect": 1,
    }

    snippets: List[str] = []
    try:
        async with httpx.AsyncClient(timeout=8.0) as client:
            response = await client.get(url, params=params)
            response.raise_for_status()
            data = response.json()
    except Exception:
        return snippets

    abstract = (data.get("AbstractText") or "").strip()
    if abstract:
        snippets.append(abstract)

    for topic in data.get("RelatedTopics", [])[:12]:
        if isinstance(topic, dict):
            text = (topic.get("Text") or "").strip()
            if text:
                snippets.append(text)
            for subtopic in topic.get("Topics", [])[:5]:
                if isinstance(subtopic, dict):
                    subtext = (subtopic.get("Text") or "").strip()
                    if subtext:
                        snippets.append(subtext)

    unique = []
    seen = set()
    for snippet in snippets:
        normalized = snippet.lower()
        if normalized in seen:
            continue
        seen.add(normalized)
        unique.append(snippet)
        if len(unique) >= 6:
            break
    return unique


async def generate_questions(skill: str, snippets: List[str]) -> List[str]:
    if not _groq_client:
        return _fallback_questions(skill)

    prompt = f"""Generate 3 to 5 practical, non-trivial assessment questions for the skill: "{skill}".

Use this public context as hints:
{snippets}

Rules:
- Questions must test practical depth, not definitions only.
- Questions should be concise and understandable for interns.
- Return ONLY JSON: {{"questions":["q1","q2","q3"]}}
"""

    try:
        response = await _groq_client.chat.completions.create(
            model="llama-3.1-8b-instant",
            messages=[{"role": "user", "content": prompt}],
            temperature=0.3,
            max_tokens=350,
        )
        content = response.choices[0].message.content.strip().replace("```json", "").replace("```", "")
        parsed = json.loads(content)
        questions = [str(question).strip() for question in parsed.get("questions", []) if str(question).strip()]
        if len(questions) >= 3:
            return questions[:5]
    except Exception:
        pass
    return _fallback_questions(skill)


def _heuristic_assessment(answers: List[dict]) -> dict:
    text = " ".join((item.get("answer") or "").lower() for item in answers)
    signal_words = {
        "advanced": ["optimized", "scalability", "benchmark", "profiling", "trade-off", "architecture"],
        "intermediate": ["debug", "implementation", "api", "error", "deployment", "design"],
        "beginner": ["learning", "basic", "tutorial", "new", "started"],
    }
    advanced_hits = sum(word in text for word in signal_words["advanced"])
    intermediate_hits = sum(word in text for word in signal_words["intermediate"])

    if advanced_hits >= 3:
        return {"level": "advanced", "confidence": 0.78}
    if intermediate_hits >= 2:
        return {"level": "intermediate", "confidence": 0.66}
    return {"level": "beginner", "confidence": 0.52}


async def evaluate_answers(skill: str, answers: List[dict], snippets: List[str]) -> dict:
    if not answers:
        return {
            "level": "beginner",
            "confidence": 0.0,
            "summary": "No answers submitted.",
            "gaps": [],
        }

    if not _groq_client:
        heuristic = _heuristic_assessment(answers)
        return {
            "level": heuristic["level"],
            "confidence": heuristic["confidence"],
            "summary": f"Estimated {heuristic['level']} from response depth.",
            "gaps": [],
        }

    prompt = f"""Assess this intern's skill level in "{skill}" based on their answers.

Public context:
{snippets}

Answers:
{answers}

Return ONLY JSON:
{{
  "level":"beginner|intermediate|advanced",
  "confidence":0.0,
  "summary":"one sentence",
  "gaps":["gap1","gap2"]
}}
"""

    try:
        response = await _groq_client.chat.completions.create(
            model="llama-3.1-8b-instant",
            messages=[{"role": "user", "content": prompt}],
            temperature=0.2,
            max_tokens=350,
        )
        content = response.choices[0].message.content.strip().replace("```json", "").replace("```", "")
        parsed = json.loads(content)

        level = (parsed.get("level") or "beginner").lower().strip()
        if level not in {"beginner", "intermediate", "advanced"}:
            level = "beginner"
        confidence = float(parsed.get("confidence", 0.0))
        confidence = max(0.0, min(confidence, 1.0))
        return {
            "level": level,
            "confidence": confidence,
            "summary": parsed.get("summary", ""),
            "gaps": parsed.get("gaps", []),
        }
    except Exception:
        heuristic = _heuristic_assessment(answers)
        return {
            "level": heuristic["level"],
            "confidence": heuristic["confidence"],
            "summary": f"Estimated {heuristic['level']} from response depth.",
            "gaps": [],
        }
