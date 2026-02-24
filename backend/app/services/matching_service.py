from typing import Dict, List
import json

from groq import AsyncGroq

from app.config import settings
from app.database import get_db


client = AsyncGroq(api_key=settings.GROQ_API_KEY)


def _skill_names(skills: List[dict]) -> set[str]:
    normalized = set()
    for skill in skills:
        if isinstance(skill, str):
            name = skill.strip().lower()
        else:
            name = (skill.get("name", "") or "").strip().lower()
        if name:
            normalized.add(name)
    return normalized


async def _latest_resume_skill_names(db, user_id: str) -> set[str]:
    resume = await db.resume_parses.find_one(
        {"user_id": user_id},
        sort=[("parsed_at", -1)],
        projection={"extracted_skills": 1},
    )
    if not resume:
        return set()
    return _skill_names(resume.get("extracted_skills", []))


async def score_intern_for_team(db, intern: dict, team: dict) -> dict:
    """
    Compute a normalized 0-100 matching score.
    Includes resume-parsed skills to re-evaluate fit continuously.
    """
    required = _skill_names(team.get("required_skills", []))
    if not required:
        return {
            "score": 0.0,
            "coverage": 0.0,
            "reason": "Team has no required skills defined",
            "profile_overlap": 0,
            "resume_overlap": 0,
            "overlap": 0,
        }

    profile_skills = _skill_names(intern.get("skills", []))
    resume_skills = await _latest_resume_skill_names(db, intern.get("user_id", ""))

    combined = profile_skills | resume_skills
    overlap = len(combined & required)
    if overlap == 0:
        return {
            "score": 0.0,
            "coverage": 0.0,
            "reason": "No required skill overlap",
            "profile_overlap": 0,
            "resume_overlap": 0,
            "overlap": 0,
        }

    profile_overlap = len(profile_skills & required)
    resume_only_overlap = len((resume_skills - profile_skills) & required)
    coverage = overlap / max(len(required), 1)

    # Weighted toward direct profile evidence, with resume-derived boost.
    score = min(
        100.0,
        round((coverage * 70.0) + ((profile_overlap / len(required)) * 20.0) + ((resume_only_overlap / len(required)) * 10.0), 2),
    )

    reason_parts = [f"matches {overlap}/{len(required)} required skills"]
    if resume_only_overlap > 0:
        reason_parts.append(f"+{resume_only_overlap} from resume parse")
    return {
        "score": score,
        "coverage": round(coverage * 100, 2),
        "reason": ", ".join(reason_parts),
        "profile_overlap": profile_overlap,
        "resume_overlap": resume_only_overlap,
        "overlap": overlap,
    }


async def rules_filter(profile: dict, teams: List[dict]) -> List[dict]:
    """
    Fast deterministic filter before AI ranking.
    Returns candidates sorted by skill overlap and capacity availability.
    """
    profile_skills = _skill_names(profile.get("skills", []))
    scored = []

    for team in teams:
        required = _skill_names(team.get("required_skills", []))
        if not required:
            continue

        current_count = team.get("current_count", 0)
        max_capacity = team.get("max_capacity", 10)
        if current_count >= max_capacity:
            continue

        overlap = len(profile_skills & required)
        if overlap == 0:
            continue

        coverage = overlap / max(len(required), 1)
        scored.append(
            {
                **team,
                "rule_score": round((coverage * 80) + ((max_capacity - current_count) / max_capacity) * 20, 2),
                "overlap": overlap,
            }
        )

    scored.sort(key=lambda t: t.get("rule_score", 0), reverse=True)
    return scored


async def get_ai_recommendations(profile: dict, candidates: List[dict]) -> dict:
    """
    Rank top candidate teams using Groq.
    Returns {"ranked_teams": [...], "summary": "..."}.
    """
    if not candidates:
        return {"ranked_teams": [], "summary": "No suitable teams found"}

    prompt = f"""Rank these teams for this intern using skills/domain fit only.

Intern profile:
{{
  "user_id": "{profile.get("user_id", "")}",
  "skills": {profile.get("skills", [])},
  "bio": "{profile.get("bio", "")[:400]}",
  "domain": "{profile.get("domain", "")}",
  "experience_level": "{profile.get("experience_level", "")}"
}}

Candidate teams:
{[
    {
        "team_id": str(t.get("_id", "")),
        "name": t.get("name", ""),
        "required_skills": t.get("required_skills", []),
        "current_count": t.get("current_count", 0),
        "max_capacity": t.get("max_capacity", 10),
    }
    for t in candidates[:5]
]}

Return ONLY JSON with this format:
{{
  "rankedTeams": [
    {{
      "teamId": "team-id",
      "score": 0.0,
      "reason": "short rationale"
    }}
  ],
  "summary": "one sentence summary"
}}
"""

    try:
        response = await client.chat.completions.create(
            model="llama-3.1-8b-instant",
            messages=[{"role": "user", "content": prompt}],
            temperature=0.2,
            max_tokens=500,
        )
        content = response.choices[0].message.content.strip()
        cleaned = content.replace("```json", "").replace("```", "").strip()
        parsed = json.loads(cleaned)
        ranked = parsed.get("rankedTeams", [])
        summary = parsed.get("summary", "")
        return {"ranked_teams": ranked, "summary": summary}
    except Exception:
        # Rule-based fallback ranking
        fallback = []
        for team in candidates[:5]:
            fallback.append(
                {
                    "teamId": str(team.get("_id", "")),
                    "score": float(team.get("rule_score", 0)),
                    "reason": f"Matches {team.get('overlap', 0)} required skills",
                }
            )
        return {"ranked_teams": fallback, "summary": "Fallback ranking based on skill overlap"}


class MatchingService:
    async def suggest_matches(self, team_id: str, limit: int = 5) -> List[Dict]:
        db = get_db()
        team = await db.teams.find_one({"_id": team_id})
        if not team:
            return []

        available_interns = await db.interns.find({"status": {"$in": ["available", "assigned"]}}).to_list(length=400)
        if not available_interns:
            return []

        scored = []
        for intern in available_interns:
            membership_count = await db.memberships.count_documents(
                {"intern_id": intern["user_id"], "active": True}
            )
            if membership_count >= 3:
                continue

            existing_in_team = await db.memberships.find_one(
                {"team_id": team_id, "intern_id": intern["user_id"], "active": True}
            )
            if existing_in_team:
                continue

            score_result = await score_intern_for_team(db, intern, team)
            if score_result["score"] <= 0:
                continue

            scored.append(
                {
                    "intern_id": str(intern["_id"]),
                    "intern_user_id": intern["user_id"],
                    "score": score_result["score"],
                    "reason": score_result["reason"],
                    "coverage": score_result["coverage"],
                    "resume_overlap": score_result["resume_overlap"],
                }
            )

        scored.sort(key=lambda x: x["score"], reverse=True)
        return scored[:limit]

    async def suggest_teams_for_intern(self, intern: dict, limit: int = 5) -> List[Dict]:
        db = get_db()
        teams = await db.teams.find({"status": "active"}).to_list(length=200)
        active_team_ids = await db.memberships.distinct(
            "team_id",
            {"intern_id": intern["user_id"], "active": True},
        )

        results = []
        for team in teams:
            team_id = str(team["_id"])
            if team_id in active_team_ids:
                continue

            current_capacity = await db.memberships.count_documents({"team_id": team_id, "active": True})
            max_capacity = team.get("max_capacity", 10)
            if current_capacity >= max_capacity:
                continue

            score_result = await score_intern_for_team(db, intern, team)
            if score_result["score"] <= 0:
                continue

            results.append(
                {
                    "team_id": team_id,
                    "team_name": team.get("name"),
                    "description": team.get("description"),
                    "required_skills": team.get("required_skills", []),
                    "current_capacity": current_capacity,
                    "max_capacity": max_capacity,
                    "match_score": score_result["score"],
                    "match_reason": score_result["reason"],
                    "resume_overlap": score_result["resume_overlap"],
                    "coverage": score_result["coverage"],
                }
            )

        results.sort(key=lambda x: x["match_score"], reverse=True)
        return results[:limit]


matching_service = MatchingService()
