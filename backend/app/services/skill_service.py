from datetime import datetime
from typing import List
import json
import uuid


LEVEL_ORDER = {"beginner": 1, "intermediate": 2, "advanced": 3}


def _normalize_level(level: str) -> str:
    value = (level or "").lower().strip()
    if value in LEVEL_ORDER:
        return value
    return "beginner"


async def record_skill_snapshot(db, user_id: str, skills: List[dict], source: str = "manual"):
    """
    Record a point-in-time snapshot of skills.
    Called whenever skills change (manual update, resume parse, AI inference).
    """
    if not skills:
        return

    now = datetime.utcnow()
    records = []
    for skill in skills:
        name = (skill.get("name") or "").strip()
        if not name:
            continue
        level = _normalize_level(skill.get("level") or skill.get("proficiency", "beginner"))
        records.append(
            {
                "snapshot_id": str(uuid.uuid4()),
                "user_id": user_id,
                "skill_name": name,
                "level": level,
                "recorded_at": now,
                "source": source,  # manual | resume | ai-inferred
            }
        )

    if records:
        await db.skill_history.insert_many(records)


async def get_skill_progression(db, user_id: str) -> dict:
    raw = await db.skill_history.find(
        {"user_id": user_id},
        {"_id": 0},
    ).sort("recorded_at", 1).to_list(2000)

    by_skill = {}
    for record in raw:
        name = record["skill_name"]
        by_skill.setdefault(name, []).append(
            {
                "level": record["level"],
                "recorded_at": record["recorded_at"].isoformat(),
                "source": record["source"],
            }
        )

    result = []
    for skill_name, history in by_skill.items():
        first_level = history[0]["level"]
        last_level = history[-1]["level"]
        progressed = LEVEL_ORDER.get(last_level, 0) > LEVEL_ORDER.get(first_level, 0)
        result.append(
            {
                "skill_name": skill_name,
                "current_level": last_level,
                "first_seen": history[0]["recorded_at"],
                "last_updated": history[-1]["recorded_at"],
                "progressed": progressed,
                "history": history,
            }
        )

    return {"skills": sorted(result, key=lambda x: x["skill_name"]), "total_skills": len(result)}


async def ai_infer_skill_growth(db, groq_client, user_id: str):
    """
    Autonomous agent: infer likely skill growth from active placements.
    Best-effort only; creates confirmation notification.
    """
    profile = await db.interns.find_one({"user_id": user_id})
    if not profile:
        return

    memberships = await db.memberships.find(
        {"intern_id": user_id, "active": True},
        {"_id": 0},
    ).to_list(20)
    if not memberships:
        return

    team_domains = []
    for membership in memberships:
        team = await db.teams.find_one(
            {"_id": membership["team_id"]},
            {"domain": 1, "required_skills": 1, "name": 1},
        )
        if team:
            team_domains.append(
                {
                    "teamName": team.get("name", ""),
                    "domain": team.get("domain", ""),
                    "skills": [s.get("name", "") for s in team.get("required_skills", [])],
                }
            )

    current_skills = profile.get("skills", [])
    prompt = f"""An intern has been working in these teams/domains:
{team_domains}

Current skills:
{current_skills}

Infer up to 3 realistic NEW or improved technical skills.
Return ONLY JSON:
{{"inferredSkills":[{{"name":"...", "level":"beginner|intermediate|advanced", "reason":"short reason"}}]}}
Return empty array when uncertain."""

    try:
        response = await groq_client.chat.completions.create(
            model="llama-3.1-8b-instant",
            messages=[{"role": "user", "content": prompt}],
            temperature=0.2,
            max_tokens=400,
        )
        content = response.choices[0].message.content.replace("```json", "").replace("```", "").strip()
        result = json.loads(content)
    except Exception:
        return

    inferred = []
    for item in result.get("inferredSkills", []):
        name = (item.get("name") or "").strip()
        if not name:
            continue
        inferred.append(
            {
                "name": name,
                "level": _normalize_level(item.get("level", "beginner")),
                "reason": item.get("reason", ""),
            }
        )

    if not inferred:
        return

    await record_skill_snapshot(db, user_id, inferred, source="ai-inferred")
    await db.notifications.insert_one(
        {
            "notification_id": str(uuid.uuid4()),
            "user_id": user_id,
            "message": f"AI inferred {len(inferred)} new skill(s) from your team work. Confirm in your profile.",
            "type": "skill-inference",
            "read": False,
            "payload": {"inferred_skills": inferred},
            "created_at": datetime.utcnow(),
        }
    )
