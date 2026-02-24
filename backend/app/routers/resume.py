from datetime import datetime
import uuid

from fastapi import APIRouter, BackgroundTasks, Depends, File, HTTPException, UploadFile

from app.database import get_db
from app.services.audit_service import log_event
from app.services.auth_service import get_current_user
from app.services.resume_service import (
    extract_text_from_pdf,
    merge_resume_into_profile,
    parse_resume_with_groq,
)
from app.services.matching_service import score_intern_for_team
from app.services.skill_service import record_skill_snapshot

router = APIRouter(prefix="/resume", tags=["resume"])

MAX_FILE_SIZE = 5 * 1024 * 1024  # 5MB
PENDING_PROPOSAL_STATUSES = ["pending_lead", "pending_intern"]


async def _recalculate_intern_proposal_scores(db, user_id: str) -> int:
    """Refresh pending proposal scores after profile/resume updates."""
    intern = await db.interns.find_one({"user_id": user_id})
    if not intern:
        return 0

    proposals = await db.match_proposals.find(
        {"intern_user_id": user_id, "status": {"$in": PENDING_PROPOSAL_STATUSES}},
        {"proposal_id": 1, "team_id": 1},
    ).to_list(200)

    updated = 0
    for proposal in proposals:
        team = await db.teams.find_one({"_id": proposal.get("team_id")})
        if not team:
            continue

        score_result = await score_intern_for_team(db, intern, team)
        await db.match_proposals.update_one(
            {"proposal_id": proposal.get("proposal_id")},
            {
                "$set": {
                    "match_score": score_result.get("score", 0),
                    "match_reason": score_result.get("reason", ""),
                    "updated_at": datetime.utcnow(),
                }
            },
        )
        updated += 1
    return updated


@router.post("/upload")
async def upload_resume(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    current_user=Depends(get_current_user),
    db=Depends(get_db),
):
    if current_user.role.value != "intern":
        raise HTTPException(status_code=403, detail="Only interns can upload resumes")

    if not file.filename or not file.filename.lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Only PDF files are supported")

    contents = await file.read()
    if len(contents) > MAX_FILE_SIZE:
        raise HTTPException(status_code=400, detail="File too large (max 5MB)")

    raw_text = await extract_text_from_pdf(contents)
    if not raw_text or len(raw_text) < 50:
        raise HTTPException(
            status_code=400,
            detail="Could not extract text from PDF. Upload a text-based PDF.",
        )

    parsed = await parse_resume_with_groq(raw_text)

    parse_record = {
        "parse_id": str(uuid.uuid4()),
        "user_id": str(current_user.id),
        "raw_text_length": len(raw_text),
        "raw_text": raw_text[:5000],
        "extracted_skills": parsed.get("skills", []),
        "extracted_domain": parsed.get("domain", ""),
        "confidence": parsed.get("confidence", 0),
        "summary": parsed.get("summary", ""),
        "parsed_at": datetime.utcnow(),
    }
    await db.resume_parses.insert_one(parse_record)

    merge_result = await merge_resume_into_profile(db, str(current_user.id), parsed)
    scores_recalculated = await _recalculate_intern_proposal_scores(db, str(current_user.id))
    background_tasks.add_task(
        record_skill_snapshot,
        db,
        str(current_user.id),
        parsed.get("skills", []),
        "resume",
    )

    await log_event(
        db,
        str(current_user.id),
        "RESUME_PARSED",
        "intern_profile",
        str(current_user.id),
        {"skills_found": len(parsed.get("skills", [])), "confidence": parsed.get("confidence", 0)},
    )

    return {
        "message": "Resume parsed and profile updated",
        "parsed": {
            "skills": parsed.get("skills", []),
            "domain": parsed.get("domain", ""),
            "interests": parsed.get("interests", []),
            "experience_level": parsed.get("experience_level", ""),
            "summary": parsed.get("summary", ""),
            "confidence": parsed.get("confidence", 0),
        },
        "merge_result": merge_result,
        "scores_recalculated": scores_recalculated,
    }


@router.get("/history")
async def get_parse_history(current_user=Depends(get_current_user), db=Depends(get_db)):
    records = (
        await db.resume_parses.find({"user_id": str(current_user.id)}, {"_id": 0, "raw_text": 0})
        .sort("parsed_at", -1)
        .limit(10)
        .to_list(10)
    )
    return records
