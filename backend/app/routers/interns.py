from fastapi import APIRouter, Depends, HTTPException, status
from typing import List, Optional
from datetime import datetime
import uuid
from pymongo import ReturnDocument

from app.models import InternCreate, InternUpdate, InternResponse, InternStatus, Role
from app.services.auth_service import get_current_user
from app.services.audit_service import log_audit
from app.models import AuditAction
from app.database import get_db
from app.services.questionnaire_service import (
    evaluate_answers,
    fetch_duckduckgo_context,
    generate_questions,
)
from app.services.skill_service import record_skill_snapshot

router = APIRouter(prefix="/interns", tags=["interns"])


async def get_intern_admin_or_lead(current_user=Depends(get_current_user)):
    if current_user.role not in [Role.TEAM_LEAD, Role.ADMIN]:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied",
        )
    return current_user


async def get_intern_user_only(current_user=Depends(get_current_user)):
    if current_user.role != Role.INTERN:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only interns can access this endpoint",
        )
    return current_user


async def _map_interns_with_user(db, interns: list[dict]) -> list[InternResponse]:
    user_ids = [intern.get("user_id") for intern in interns if intern.get("user_id")]
    users = await db.users.find(
        {"_id": {"$in": user_ids}},
        {"full_name": 1, "email": 1},
    ).to_list(length=max(len(user_ids), 1))
    user_map = {user["_id"]: user for user in users}
    return [
        InternResponse(
            **{
                **intern,
                "id": str(intern["_id"]),
                "full_name": user_map.get(intern.get("user_id"), {}).get("full_name"),
                "email": user_map.get(intern.get("user_id"), {}).get("email"),
            }
        )
        for intern in interns
    ]


@router.get("/", response_model=List[InternResponse])
async def list_interns(
    status_filter: Optional[InternStatus] = None,
    skill: Optional[str] = None,
    current_user=Depends(get_intern_admin_or_lead),
):
    """
    Admin: list all interns.
    Team lead: list only AI-recommended interns for teams they lead.
    """
    db = get_db()
    query = {}

    if status_filter:
        query["status"] = status_filter.value

    if skill:
        query["skills.name"] = skill

    if current_user.role == Role.ADMIN:
        interns = await db.interns.find(query).to_list(length=200)
        return await _map_interns_with_user(db, interns)

    team_ids = await db.teams.distinct("_id", {"team_lead_id": str(current_user.id)})
    if not team_ids:
        return []

    recommended_user_ids = await db.match_proposals.distinct(
        "intern_user_id",
        {
            "team_id": {"$in": team_ids},
            "status": {"$in": ["pending_lead", "pending_intern", "accepted"]},
        },
    )
    if not recommended_user_ids:
        return []

    lead_query = {**query, "user_id": {"$in": recommended_user_ids}}
    interns = await db.interns.find(lead_query).to_list(length=200)
    return await _map_interns_with_user(db, interns)


@router.get("/me", response_model=InternResponse)
async def get_my_profile(current_user=Depends(get_intern_user_only)):
    """Get current intern's profile."""
    db = get_db()
    intern = await db.interns.find_one({"user_id": str(current_user.id)})

    if not intern:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Intern profile not found",
        )

    user = await db.users.find_one({"_id": intern.get("user_id")}, {"full_name": 1, "email": 1})
    return InternResponse(
        **{
            **intern,
            "id": str(intern["_id"]),
            "full_name": user.get("full_name") if user else None,
            "email": user.get("email") if user else None,
        }
    )


@router.put("/me", response_model=InternResponse)
async def update_my_profile(
    updates: InternUpdate,
    current_user=Depends(get_intern_user_only),
):
    """Update current intern's profile."""
    db = get_db()

    update_data = updates.model_dump(exclude_unset=True)
    update_data["updated_at"] = datetime.utcnow()

    result = await db.interns.find_one_and_update(
        {"user_id": str(current_user.id)},
        {"$set": update_data},
        return_document=ReturnDocument.AFTER,
    )

    if not result:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Intern profile not found",
        )

    # Log audit
    await log_audit(
        user_id=str(current_user.id),
        action=AuditAction.UPDATE,
        resource_type="intern_profile",
        resource_id=str(result["_id"]),
        details=update_data,
    )
    user = await db.users.find_one({"_id": result.get("user_id")}, {"full_name": 1, "email": 1})
    return InternResponse(
        **{
            **result,
            "id": str(result["_id"]),
            "full_name": user.get("full_name") if user else None,
            "email": user.get("email") if user else None,
        }
    )


@router.get("/{intern_id}", response_model=InternResponse)
async def get_intern(
    intern_id: str,
    current_user=Depends(get_current_user),
):
    """Get intern by ID (admin only)."""
    if current_user.role != Role.ADMIN:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only admins can view arbitrary intern profiles",
        )

    db = get_db()
    intern = await db.interns.find_one({"_id": intern_id})

    if not intern:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Intern not found",
        )

    user = await db.users.find_one({"_id": intern.get("user_id")}, {"full_name": 1, "email": 1})
    return InternResponse(
        **{
            **intern,
            "id": str(intern["_id"]),
            "full_name": user.get("full_name") if user else None,
            "email": user.get("email") if user else None,
        }
    )


@router.post("/", response_model=InternResponse)
async def create_intern(
    intern_data: InternCreate,
    current_user=Depends(get_current_user),
):
    """Create a new intern (admin only)."""
    if current_user.role != Role.ADMIN:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only admins can create intern profiles",
        )

    db = get_db()

    intern = intern_data.model_dump()
    intern["_id"] = str(uuid.uuid4())
    intern["created_at"] = datetime.utcnow()
    intern["updated_at"] = datetime.utcnow()

    result = await db.interns.insert_one(intern)
    intern["id"] = str(result.inserted_id)

    return InternResponse(**intern)


@router.post("/questionnaire/generate")
async def generate_skill_questionnaire(data: dict, current_user=Depends(get_current_user)):
    if current_user.role != Role.INTERN:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Only interns can generate questionnaires")

    skill = (data.get("skill") or "").strip()
    if not skill:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Skill is required")

    db = get_db()
    context_snippets = await fetch_duckduckgo_context(skill)
    questions = await generate_questions(skill, context_snippets)

    questionnaire_id = str(uuid.uuid4())
    await db.skill_questionnaires.insert_one(
        {
            "questionnaire_id": questionnaire_id,
            "user_id": str(current_user.id),
            "skill": skill,
            "questions": questions,
            "web_context": context_snippets,
            "status": "open",
            "created_at": datetime.utcnow(),
        }
    )

    await log_audit(
        user_id=str(current_user.id),
        action=AuditAction.CREATE,
        resource_type="skill_questionnaire",
        resource_id=questionnaire_id,
        details={"skill": skill, "question_count": len(questions)},
    )
    return {
        "questionnaire_id": questionnaire_id,
        "skill": skill,
        "questions": questions,
        "context_snippets": context_snippets[:3],
    }


@router.post("/questionnaire/submit")
async def submit_skill_questionnaire(data: dict, current_user=Depends(get_current_user)):
    if current_user.role != Role.INTERN:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Only interns can submit questionnaires")

    questionnaire_id = (data.get("questionnaire_id") or "").strip()
    if not questionnaire_id:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="questionnaire_id is required")

    answers = data.get("answers", [])
    if not isinstance(answers, list) or not answers:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="answers must be a non-empty list")

    db = get_db()
    questionnaire = await db.skill_questionnaires.find_one(
        {"questionnaire_id": questionnaire_id, "user_id": str(current_user.id)}
    )
    if not questionnaire:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Questionnaire not found")
    if questionnaire.get("status") != "open":
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Questionnaire already submitted")

    normalized_answers = []
    for item in answers:
        question = str(item.get("question", "")).strip()
        answer = str(item.get("answer", "")).strip()
        if question and answer:
            normalized_answers.append({"question": question, "answer": answer})
    if not normalized_answers:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="No valid answers provided")

    assessment = await evaluate_answers(
        questionnaire.get("skill", ""),
        normalized_answers,
        questionnaire.get("web_context", []),
    )

    intern = await db.interns.find_one({"user_id": str(current_user.id)})
    if not intern:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Intern profile not found")

    skill_name = questionnaire.get("skill", "").strip()
    level = assessment.get("level", "beginner")
    existing_skills = intern.get("skills", [])
    updated_skills = []
    found = False
    for skill in existing_skills:
        if (skill.get("name", "")).lower() == skill_name.lower():
            found = True
            updated = dict(skill)
            updated["proficiency"] = level
            updated_skills.append(updated)
        else:
            updated_skills.append(skill)
    if not found:
        updated_skills.append({"name": skill_name, "proficiency": level})

    await db.interns.update_one(
        {"user_id": str(current_user.id)},
        {"$set": {"skills": updated_skills, "updated_at": datetime.utcnow()}},
    )
    await record_skill_snapshot(
        db,
        str(current_user.id),
        [{"name": skill_name, "level": level}],
        source="ai-inferred",
    )

    await db.skill_questionnaires.update_one(
        {"questionnaire_id": questionnaire_id},
        {
            "$set": {
                "status": "completed",
                "answers": normalized_answers,
                "result": assessment,
                "completed_at": datetime.utcnow(),
            }
        },
    )

    await log_audit(
        user_id=str(current_user.id),
        action=AuditAction.UPDATE,
        resource_type="skill_questionnaire",
        resource_id=questionnaire_id,
        details={"skill": skill_name, "assessed_level": level},
    )
    return {
        "message": "Questionnaire submitted and skill profile updated",
        "skill": skill_name,
        "assessment": assessment,
    }
