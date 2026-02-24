import json
from datetime import datetime

import fitz  # PyMuPDF
from groq import AsyncGroq

from app.config import settings

groq_client = AsyncGroq(api_key=settings.GROQ_API_KEY)


def _normalize_level(value: str) -> str:
    level = (value or "").strip().lower()
    if level in {"beginner", "intermediate", "advanced"}:
        return level
    return "beginner"


async def extract_text_from_pdf(pdf_bytes: bytes) -> str:
    doc = fitz.open(stream=pdf_bytes, filetype="pdf")
    try:
        text = "".join(page.get_text() for page in doc)
        return text.strip()
    finally:
        doc.close()


async def parse_resume_with_groq(raw_text: str) -> dict:
    truncated = raw_text[:3000]
    prompt = f"""You are a resume parser. Extract structured information from this resume text.

Resume:
\"\"\"
{truncated}
\"\"\"

Return ONLY valid JSON with this exact structure:
{{
  "skills": [
    {{"name": "Python", "level": "advanced"}},
    {{"name": "React", "level": "intermediate"}}
  ],
  "domain": "Backend Engineering",
  "interests": ["distributed systems", "open source"],
  "experienceLevel": "junior",
  "summary": "One sentence summary of this candidate"
}}

Rules:
- skill levels must be: beginner, intermediate, or advanced
- experienceLevel must be: fresher, junior, or mid
- Extract only concrete, verifiable technical skills
- domain should be a broad area like "Frontend", "Data Science", "DevOps", "Mobile", etc.
- Return NO markdown, NO explanation, pure JSON only."""

    try:
        response = await groq_client.chat.completions.create(
            model="llama-3.3-70b-versatile",
            messages=[{"role": "user", "content": prompt}],
            temperature=0.1,
            max_tokens=800,
        )
        content = response.choices[0].message.content.strip()
        cleaned = content.replace("```json", "").replace("```", "").strip()
        parsed = json.loads(cleaned)
    except Exception:
        parsed = {}
        cleaned = ""

    skills = []
    for skill in parsed.get("skills", []):
        name = (skill.get("name") or "").strip()
        if not name:
            continue
        level = _normalize_level(skill.get("level", "beginner"))
        skills.append({"name": name, "level": level, "proficiency": level})

    experience_level = (parsed.get("experienceLevel") or "fresher").strip().lower()
    if experience_level not in {"fresher", "junior", "mid"}:
        experience_level = "fresher"

    if parsed:
        return {
            "skills": skills,
            "domain": parsed.get("domain", ""),
            "interests": parsed.get("interests", []),
            "experience_level": experience_level,
            "summary": parsed.get("summary", ""),
            "confidence": 0.85,
        }

    return {
        "skills": [],
        "domain": "",
        "interests": [],
        "experience_level": "fresher",
        "summary": "",
        "confidence": 0.0,
        "raw_groq_output": cleaned,
    }


async def merge_resume_into_profile(db, user_id: str, parsed: dict):
    """
    Merge parsed resume data into intern profile while preserving manual edits.
    Only non-existing skills are appended.
    """
    existing = await db.interns.find_one({"user_id": user_id}) or {}
    existing_skill_names = {s.get("name", "").lower() for s in existing.get("skills", [])}

    new_skills = [
        {"name": s["name"], "proficiency": s.get("proficiency", "beginner")}
        for s in parsed.get("skills", [])
        if s.get("name", "").lower() not in existing_skill_names
    ]

    update = {}
    if new_skills:
        update["$push"] = {"skills": {"$each": new_skills}}

    set_fields = {}
    if not existing.get("domain") and parsed.get("domain"):
        set_fields["domain"] = parsed["domain"]
    if not existing.get("interests") and parsed.get("interests"):
        set_fields["interests"] = parsed["interests"]
    existing_exp = existing.get("experience_level", "fresher")
    if existing_exp == "fresher" and parsed.get("experience_level") in {"junior", "mid"}:
        set_fields["experience_level"] = parsed["experience_level"]
    if parsed.get("summary"):
        set_fields["resume_summary"] = parsed["summary"]

    if set_fields:
        update["$set"] = set_fields

    if update:
        update.setdefault("$set", {})
        update["$set"]["updated_at"] = datetime.utcnow()
        await db.interns.update_one({"user_id": user_id}, update, upsert=True)

    return {"added_skills": len(new_skills), "fields_updated": list(set_fields.keys())}
