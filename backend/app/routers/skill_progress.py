from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException

from app.database import get_db
from app.services.auth_service import get_current_user, require_role
from app.services.skill_service import get_skill_progression, record_skill_snapshot

router = APIRouter(prefix="/skills", tags=["skills"])


@router.get("/progression")
async def get_my_progression(current_user=Depends(get_current_user), db=Depends(get_db)):
    return await get_skill_progression(db, str(current_user.id))


@router.get("/progression/{intern_id}")
async def get_intern_progression(
    intern_id: str,
    current_user=Depends(require_role("team_lead", "admin")),
    db=Depends(get_db),
):
    return await get_skill_progression(db, intern_id)


@router.post("/update")
async def update_skills(data: dict, current_user=Depends(get_current_user), db=Depends(get_db)):
    if current_user.role.value != "intern":
        raise HTTPException(status_code=403, detail="Only interns can update their own skills")

    incoming = data.get("skills", [])
    skills = []
    for skill in incoming:
        name = (skill.get("name") or "").strip()
        if not name:
            continue
        level = (skill.get("level") or skill.get("proficiency") or "beginner").lower()
        if level not in {"beginner", "intermediate", "advanced"}:
            level = "beginner"
        skills.append({"name": name, "proficiency": level})

    await db.interns.update_one(
        {"user_id": str(current_user.id)},
        {"$set": {"skills": skills, "updated_at": datetime.utcnow()}},
        upsert=True,
    )
    await record_skill_snapshot(db, str(current_user.id), skills, "manual")
    return {"message": "Skills updated and snapshot recorded", "count": len(skills)}


@router.post("/confirm-inferred")
async def confirm_inferred_skills(data: dict, current_user=Depends(get_current_user), db=Depends(get_db)):
    confirmed = data.get("skills", [])
    if confirmed:
        existing = await db.interns.find_one({"user_id": str(current_user.id)}) or {}
        existing_names = {s.get("name", "").lower() for s in existing.get("skills", [])}
        new = []
        for skill in confirmed:
            name = (skill.get("name") or "").strip()
            if not name or name.lower() in existing_names:
                continue
            level = (skill.get("level") or skill.get("proficiency") or "beginner").lower()
            if level not in {"beginner", "intermediate", "advanced"}:
                level = "beginner"
            new.append({"name": name, "proficiency": level})

        if new:
            await db.interns.update_one(
                {"user_id": str(current_user.id)},
                {"$push": {"skills": {"$each": new}}, "$set": {"updated_at": datetime.utcnow()}},
            )
            await record_skill_snapshot(db, str(current_user.id), new, "manual")

    notif_id = data.get("notification_id")
    if notif_id:
        await db.notifications.update_one(
            {"notification_id": notif_id, "user_id": str(current_user.id)},
            {"$set": {"read": True}},
        )
    return {"message": f"Confirmed {len(confirmed)} skill(s)"}
