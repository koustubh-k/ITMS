from datetime import datetime
from typing import Dict, List, Optional
import uuid

from fastapi import APIRouter, Depends, HTTPException, Query, status

from app.database import get_db
from app.models import AuditAction, Role
from app.services.audit_service import log_audit
from app.services.auth_service import get_current_user, require_role
from app.services.matching_service import matching_service, score_intern_for_team

router = APIRouter(prefix="/matching", tags=["matching"])

ACTIVE_PROPOSAL_STATUSES = {"pending_lead", "pending_intern"}


async def get_matching_user(current_user=Depends(get_current_user)):
    if current_user.role not in [Role.TEAM_LEAD, Role.ADMIN]:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied",
        )
    return current_user


async def _ensure_team_access(db, team_id: str, current_user):
    team = await db.teams.find_one({"_id": team_id})
    if not team:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Team not found",
        )

    if current_user.role == Role.TEAM_LEAD and team.get("team_lead_id") != str(current_user.id):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not authorized for this team",
        )
    return team


async def _notify_admins(db, message: str, notif_type: str, payload: Optional[dict] = None):
    admins = await db.users.find({"role": "admin"}, {"_id": 1}).to_list(20)
    for admin in admins:
        await db.notifications.insert_one(
            {
                "notification_id": str(uuid.uuid4()),
                "user_id": admin["_id"],
                "type": notif_type,
                "title": "Matching Update",
                "message": message,
                "payload": payload or {},
                "read": False,
                "created_at": datetime.utcnow(),
            }
        )


async def _proposal_to_response(db, proposal: dict) -> dict:
    team = await db.teams.find_one({"_id": proposal["team_id"]}, {"name": 1})
    intern = await db.interns.find_one({"_id": proposal["intern_profile_id"]})
    user = await db.users.find_one({"_id": proposal["intern_user_id"]}, {"full_name": 1, "email": 1})
    return {
        "proposal_id": proposal["proposal_id"],
        "team_id": proposal["team_id"],
        "team_name": team.get("name") if team else proposal.get("team_name", ""),
        "intern_id": proposal["intern_profile_id"],
        "intern_user_id": proposal["intern_user_id"],
        "intern_name": user.get("full_name", "Unknown") if user else "Unknown",
        "intern_email": user.get("email", "Unknown") if user else "Unknown",
        "skills": intern.get("skills", []) if intern else [],
        "bio": intern.get("bio") if intern else None,
        "status": proposal.get("status", "pending_lead"),
        "match_score": proposal.get("match_score", 0),
        "match_reason": proposal.get("match_reason", ""),
        "source": proposal.get("source", "team_suggested"),
        "lead_approved": proposal.get("lead_approved", False),
        "intern_approved": proposal.get("intern_approved", False),
        "auto_queue": proposal.get("auto_queue", False),
        "created_at": proposal.get("created_at"),
        "updated_at": proposal.get("updated_at"),
    }


async def _create_or_refresh_proposal(
    db,
    team: dict,
    intern: dict,
    actor_id: str,
    score: float,
    reason: str,
    source: str,
    lead_approved: bool = False,
    auto_queue: bool = False,
    rank: Optional[int] = None,
):
    query = {
        "team_id": str(team["_id"]),
        "intern_user_id": intern["user_id"],
        "status": {"$in": list(ACTIVE_PROPOSAL_STATUSES)},
    }
    existing = await db.match_proposals.find_one(query)
    now = datetime.utcnow()

    if existing:
        update = {
            "match_score": score,
            "match_reason": reason,
            "updated_at": now,
            "source": source,
            "auto_queue": existing.get("auto_queue", False) or auto_queue,
        }
        if lead_approved and not existing.get("lead_approved"):
            update.update(
                {
                    "lead_approved": True,
                    "lead_approved_at": now,
                    "status": "pending_intern",
                    "approved_by": actor_id,
                }
            )
        await db.match_proposals.update_one({"proposal_id": existing["proposal_id"]}, {"$set": update})
        return await db.match_proposals.find_one({"proposal_id": existing["proposal_id"]})

    proposal = {
        "proposal_id": str(uuid.uuid4()),
        "team_id": str(team["_id"]),
        "team_name": team.get("name", ""),
        "intern_profile_id": str(intern["_id"]),
        "intern_user_id": intern["user_id"],
        "source": source,
        "match_score": score,
        "match_reason": reason,
        "lead_approved": lead_approved,
        "intern_approved": False,
        "status": "pending_intern" if lead_approved else "pending_lead",
        "auto_queue": auto_queue,
        "rank": rank,
        "created_by": actor_id,
        "created_at": now,
        "updated_at": now,
    }
    if lead_approved:
        proposal["lead_approved_at"] = now
        proposal["approved_by"] = actor_id

    await db.match_proposals.insert_one(proposal)
    return proposal


async def _finalize_membership(db, proposal: dict, actor_id: str):
    team = await db.teams.find_one({"_id": proposal["team_id"]})
    intern = await db.interns.find_one({"_id": proposal["intern_profile_id"]})
    if not team or not intern:
        raise HTTPException(status_code=404, detail="Team or intern not found")

    current_capacity = await db.memberships.count_documents({"team_id": proposal["team_id"], "active": True})
    if current_capacity >= team.get("max_capacity", 10):
        raise HTTPException(status_code=400, detail="Team is at full capacity")

    already_member = await db.memberships.find_one(
        {"team_id": proposal["team_id"], "intern_id": proposal["intern_user_id"], "active": True}
    )
    if already_member:
        return already_member["membership_id"]

    membership_count = await db.memberships.count_documents(
        {"intern_id": proposal["intern_user_id"], "active": True}
    )
    if membership_count >= 3:
        raise HTTPException(status_code=400, detail="Intern has reached max team limit")

    membership_id = str(uuid.uuid4())
    await db.memberships.insert_one(
        {
            "membership_id": membership_id,
            "team_id": proposal["team_id"],
            "intern_id": proposal["intern_user_id"],
            "assigned_by": actor_id,
            "type": "ai-mutual",
            "active": True,
            "assigned_at": datetime.utcnow(),
            "created_at": datetime.utcnow(),
            "match_score": proposal.get("match_score", 0),
            "proposal_id": proposal["proposal_id"],
        }
    )

    await db.teams.update_one(
        {"_id": proposal["team_id"]},
        {"$addToSet": {"member_ids": proposal["intern_profile_id"]}, "$set": {"updated_at": datetime.utcnow()}},
    )
    await db.interns.update_one(
        {"_id": proposal["intern_profile_id"]},
        {"$set": {"status": "assigned", "team_id": proposal["team_id"], "updated_at": datetime.utcnow()}},
    )
    await db.match_proposals.update_one(
        {"proposal_id": proposal["proposal_id"]},
        {
            "$set": {
                "status": "accepted",
                "intern_approved": True,
                "intern_approved_at": datetime.utcnow(),
                "accepted_at": datetime.utcnow(),
                "updated_at": datetime.utcnow(),
                "membership_id": membership_id,
            }
        },
    )
    return membership_id


async def _offer_next_auto_candidate(db, team_id: str, actor_id: str):
    matches = await matching_service.suggest_matches(team_id, limit=20)
    if not matches:
        return None

    team = await db.teams.find_one({"_id": team_id})
    if not team:
        return None

    for idx, match in enumerate(matches):
        intern = await db.interns.find_one({"_id": match["intern_id"]})
        if not intern:
            continue
        existing = await db.match_proposals.find_one(
            {
                "team_id": team_id,
                "intern_user_id": intern["user_id"],
                "status": {"$in": ["pending_lead", "pending_intern", "accepted"]},
            }
        )
        if existing:
            continue
        proposal = await _create_or_refresh_proposal(
            db=db,
            team=team,
            intern=intern,
            actor_id=actor_id,
            score=match.get("score", 0),
            reason=match.get("reason", ""),
            source="auto_queue",
            lead_approved=True,
            auto_queue=True,
            rank=idx + 1,
        )
        await db.notifications.insert_one(
            {
                "notification_id": str(uuid.uuid4()),
                "user_id": intern["user_id"],
                "type": "matching",
                "title": "Team Offer",
                "message": f"New AI-matched team offer from {team.get('name')}. Accept or reject.",
                "payload": {"proposal_id": proposal["proposal_id"], "team_id": team_id},
                "read": False,
                "created_at": datetime.utcnow(),
            }
        )
        return proposal["proposal_id"]

    return None


@router.get("/team/{team_id}", response_model=List[Dict])
async def get_team_matches(
    team_id: str,
    limit: int = Query(5, ge=1, le=20),
    current_user=Depends(get_matching_user),
):
    db = get_db()
    team = await _ensure_team_access(db, team_id, current_user)

    # Refresh proposal pool from latest scores.
    matches = await matching_service.suggest_matches(team_id, limit=max(limit * 3, limit))
    for idx, match in enumerate(matches[:limit]):
        intern = await db.interns.find_one({"_id": match["intern_id"]})
        if not intern:
            continue
        await _create_or_refresh_proposal(
            db=db,
            team=team,
            intern=intern,
            actor_id=str(current_user.id),
            score=match.get("score", 0),
            reason=match.get("reason", ""),
            source="team_suggested",
            rank=idx + 1,
        )

    proposals = await db.match_proposals.find(
        {"team_id": team_id, "status": {"$in": ["pending_lead", "pending_intern", "accepted"]}},
    ).sort([("status", 1), ("match_score", -1), ("updated_at", -1)]).to_list(50)

    result = []
    for proposal in proposals:
        result.append(await _proposal_to_response(db, proposal))

    await log_audit(
        user_id=str(current_user.id),
        action=AuditAction.MATCH,
        resource_type="matching",
        resource_id=team_id,
        details={"matches_count": len(result)},
    )
    return result


@router.post("/team/{team_id}/intern/{intern_id}/approve")
async def approve_match(
    team_id: str,
    intern_id: str,
    current_user=Depends(get_matching_user),
):
    db = get_db()
    team = await _ensure_team_access(db, team_id, current_user)
    intern = await db.interns.find_one({"_id": intern_id})
    if not intern:
        raise HTTPException(status_code=404, detail="Intern not found")

    score_result = await score_intern_for_team(db, intern, team)
    if score_result["score"] <= 0:
        raise HTTPException(status_code=400, detail="Intern does not match required skills")

    proposal = await _create_or_refresh_proposal(
        db=db,
        team=team,
        intern=intern,
        actor_id=str(current_user.id),
        score=score_result["score"],
        reason=score_result["reason"],
        source="team_suggested",
        lead_approved=True,
    )

    await db.notifications.insert_one(
        {
            "notification_id": str(uuid.uuid4()),
            "user_id": intern["user_id"],
            "type": "matching",
            "title": "Team Offer",
            "message": f"{team.get('name')} shortlisted you. Approve to join.",
            "payload": {"proposal_id": proposal["proposal_id"], "team_id": team_id},
            "read": False,
            "created_at": datetime.utcnow(),
        }
    )

    await log_audit(
        user_id=str(current_user.id),
        action=AuditAction.MATCH,
        resource_type="matching_lead_approved",
        resource_id=proposal["proposal_id"],
        details={"intern_id": intern_id, "team_id": team_id, "score": score_result["score"]},
    )
    return {
        "message": "Lead approval recorded. Waiting for intern approval.",
        "proposal_id": proposal["proposal_id"],
    }


@router.post("/proposals/{proposal_id}/lead-reject")
async def lead_reject_proposal(
    proposal_id: str,
    current_user=Depends(get_matching_user),
):
    db = get_db()
    proposal = await db.match_proposals.find_one({"proposal_id": proposal_id})
    if not proposal:
        raise HTTPException(status_code=404, detail="Proposal not found")

    await _ensure_team_access(db, proposal["team_id"], current_user)
    if proposal.get("status") not in {"pending_lead", "pending_intern"}:
        raise HTTPException(status_code=400, detail="Only pending proposals can be rejected")

    await db.match_proposals.update_one(
        {"proposal_id": proposal_id},
        {
            "$set": {
                "status": "lead_rejected",
                "lead_approved": False,
                "intern_approved": False,
                "updated_at": datetime.utcnow(),
                "rejected_by": str(current_user.id),
            }
        },
    )

    next_proposal_id = None
    if proposal.get("auto_queue"):
        next_proposal_id = await _offer_next_auto_candidate(db, proposal["team_id"], actor_id=str(current_user.id))

    await db.notifications.insert_one(
        {
            "notification_id": str(uuid.uuid4()),
            "user_id": proposal["intern_user_id"],
            "type": "matching",
            "title": "Proposal Update",
            "message": "A team lead rejected this match proposal.",
            "payload": {"proposal_id": proposal_id, "team_id": proposal["team_id"]},
            "read": False,
            "created_at": datetime.utcnow(),
        }
    )
    await log_audit(
        user_id=str(current_user.id),
        action=AuditAction.UPDATE,
        resource_type="matching_lead_rejected",
        resource_id=proposal_id,
        details={"team_id": proposal["team_id"], "auto_next": bool(next_proposal_id)},
    )
    return {"message": "Proposal rejected by team lead", "next_proposal_id": next_proposal_id}


@router.post("/team/{team_id}/auto-approve")
async def auto_approve_top_matches(
    team_id: str,
    limit: int = Query(5, ge=1, le=10),
    current_user=Depends(get_matching_user),
):
    db = get_db()
    team = await _ensure_team_access(db, team_id, current_user)

    matches = await matching_service.suggest_matches(team_id, limit=max(limit * 2, limit))
    approved = 0
    proposals = []
    for idx, match in enumerate(matches):
        if approved >= limit:
            break
        intern = await db.interns.find_one({"_id": match["intern_id"]})
        if not intern:
            continue

        proposal = await _create_or_refresh_proposal(
            db=db,
            team=team,
            intern=intern,
            actor_id=str(current_user.id),
            score=match.get("score", 0),
            reason=match.get("reason", ""),
            source="auto_approved",
            lead_approved=True,
            auto_queue=True,
            rank=idx + 1,
        )
        proposals.append(proposal["proposal_id"])
        approved += 1
        await db.notifications.insert_one(
            {
                "notification_id": str(uuid.uuid4()),
                "user_id": intern["user_id"],
                "type": "matching",
                "title": "Team Offer",
                "message": f"{team.get('name')} auto-approved your profile. Accept or reject this offer.",
                "payload": {"proposal_id": proposal["proposal_id"], "team_id": team_id},
                "read": False,
                "created_at": datetime.utcnow(),
            }
        )

    await log_audit(
        user_id=str(current_user.id),
        action=AuditAction.MATCH,
        resource_type="matching_auto_approved",
        resource_id=team_id,
        details={"approved_count": approved, "proposal_ids": proposals},
    )
    return {
        "message": f"Auto-approved top {approved} matches. Waiting for intern responses.",
        "approved_count": approved,
        "proposal_ids": proposals,
    }


@router.get("/me/proposals")
async def get_my_proposals(current_user=Depends(require_role("intern")), db=Depends(get_db)):
    proposals = await db.match_proposals.find(
        {"intern_user_id": str(current_user.id)},
    ).sort("updated_at", -1).limit(50).to_list(50)
    return [await _proposal_to_response(db, proposal) for proposal in proposals]


@router.post("/proposals/{proposal_id}/intern-approve")
async def intern_approve_proposal(
    proposal_id: str,
    current_user=Depends(require_role("intern")),
    db=Depends(get_db),
):
    proposal = await db.match_proposals.find_one({"proposal_id": proposal_id})
    if not proposal:
        raise HTTPException(status_code=404, detail="Proposal not found")
    if proposal["intern_user_id"] != str(current_user.id):
        raise HTTPException(status_code=403, detail="Cannot approve another intern's proposal")
    if proposal.get("status") != "pending_intern":
        raise HTTPException(status_code=400, detail="Proposal is not waiting for intern approval")

    membership_id = await _finalize_membership(db, proposal, actor_id=str(current_user.id))

    team = await db.teams.find_one({"_id": proposal["team_id"]}, {"team_lead_id": 1})
    if team and team.get("team_lead_id"):
        await db.notifications.insert_one(
            {
                "notification_id": str(uuid.uuid4()),
                "user_id": team["team_lead_id"],
                "type": "matching",
                "title": "Match Accepted",
                "message": "An intern accepted your team offer. Assignment finalized.",
                "payload": {"proposal_id": proposal_id, "membership_id": membership_id},
                "read": False,
                "created_at": datetime.utcnow(),
            }
        )
    await _notify_admins(
        db,
        "A mutual approval finalized an intern-team assignment.",
        "matching-admin",
        {"proposal_id": proposal_id, "team_id": proposal["team_id"]},
    )
    await log_audit(
        user_id=str(current_user.id),
        action=AuditAction.MATCH,
        resource_type="matching_mutual_accepted",
        resource_id=proposal_id,
        details={"membership_id": membership_id, "team_id": proposal["team_id"]},
    )
    return {"message": "Approved. Assignment finalized.", "membership_id": membership_id}


@router.post("/proposals/{proposal_id}/intern-reject")
async def intern_reject_proposal(
    proposal_id: str,
    current_user=Depends(require_role("intern")),
    db=Depends(get_db),
):
    proposal = await db.match_proposals.find_one({"proposal_id": proposal_id})
    if not proposal:
        raise HTTPException(status_code=404, detail="Proposal not found")
    if proposal["intern_user_id"] != str(current_user.id):
        raise HTTPException(status_code=403, detail="Cannot reject another intern's proposal")
    if proposal.get("status") not in {"pending_intern", "pending_lead"}:
        raise HTTPException(status_code=400, detail="Proposal already closed")

    await db.match_proposals.update_one(
        {"proposal_id": proposal_id},
        {
            "$set": {
                "status": "intern_rejected",
                "intern_approved": False,
                "updated_at": datetime.utcnow(),
                "intern_rejected_at": datetime.utcnow(),
            }
        },
    )

    next_proposal_id = None
    if proposal.get("auto_queue"):
        next_proposal_id = await _offer_next_auto_candidate(db, proposal["team_id"], actor_id="system-auto")

    await log_audit(
        user_id=str(current_user.id),
        action=AuditAction.UPDATE,
        resource_type="matching_intern_rejected",
        resource_id=proposal_id,
        details={"team_id": proposal["team_id"], "auto_next": bool(next_proposal_id)},
    )
    return {
        "message": "Proposal rejected",
        "next_proposal_id": next_proposal_id,
    }


@router.get("/me/team-suggestions", response_model=List[Dict])
async def get_my_team_suggestions(
    limit: int = Query(6, ge=1, le=20),
    current_user=Depends(require_role("intern")),
    db=Depends(get_db),
):
    intern = await db.interns.find_one({"user_id": str(current_user.id)})
    if not intern:
        raise HTTPException(status_code=404, detail="Intern profile not found")

    suggestions = await matching_service.suggest_teams_for_intern(intern, limit=limit)
    active_proposals = await db.match_proposals.find(
        {
            "intern_user_id": str(current_user.id),
            "status": {"$in": ["pending_lead", "pending_intern", "accepted"]},
        },
        {"team_id": 1, "status": 1, "proposal_id": 1},
    ).to_list(100)
    proposal_by_team = {p["team_id"]: p for p in active_proposals}

    for suggestion in suggestions:
        existing = proposal_by_team.get(suggestion["team_id"])
        suggestion["proposal_status"] = existing.get("status") if existing else None
        suggestion["proposal_id"] = existing.get("proposal_id") if existing else None
    return suggestions


@router.post("/team/{team_id}/request")
async def request_team_match(
    team_id: str,
    current_user=Depends(require_role("intern")),
    db=Depends(get_db),
):
    team = await db.teams.find_one({"_id": team_id, "status": "active"})
    if not team:
        raise HTTPException(status_code=404, detail="Team not found")
    intern = await db.interns.find_one({"user_id": str(current_user.id)})
    if not intern:
        raise HTTPException(status_code=404, detail="Intern profile not found")

    score_result = await score_intern_for_team(db, intern, team)
    if score_result["score"] <= 0:
        raise HTTPException(status_code=400, detail="Profile does not match team requirements yet")

    proposal = await _create_or_refresh_proposal(
        db=db,
        team=team,
        intern=intern,
        actor_id=str(current_user.id),
        score=score_result["score"],
        reason=score_result["reason"],
        source="intern_request",
        lead_approved=False,
    )

    if team.get("team_lead_id"):
        await db.notifications.insert_one(
            {
                "notification_id": str(uuid.uuid4()),
                "user_id": team["team_lead_id"],
                "type": "matching",
                "title": "New Intern Request",
                "message": "An intern requested to join your team. Review the match proposal.",
                "payload": {"proposal_id": proposal["proposal_id"], "team_id": team_id},
                "read": False,
                "created_at": datetime.utcnow(),
            }
        )

    await log_audit(
        user_id=str(current_user.id),
        action=AuditAction.MATCH,
        resource_type="matching_intern_requested",
        resource_id=proposal["proposal_id"],
        details={"team_id": team_id, "score": score_result["score"]},
    )
    return {"message": "Request sent to team lead", "proposal_id": proposal["proposal_id"]}


@router.get("/intern/{intern_id}/teams", response_model=List[Dict])
async def get_intern_team_matches(
    intern_id: str,
    limit: int = 5,
    current_user=Depends(get_current_user),
):
    db = get_db()
    intern = await db.interns.find_one({"_id": intern_id})
    if not intern:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Intern not found")

    if current_user.role == Role.ADMIN:
        pass
    elif current_user.role == Role.INTERN:
        if intern.get("user_id") != str(current_user.id):
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Cannot view another intern's suggestions")
    else:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied")

    return await matching_service.suggest_teams_for_intern(intern, limit=limit)


@router.post("/recalculate-scores")
async def recalculate_scores(
    current_user=Depends(require_role("admin")),
    db=Depends(get_db),
):
    proposals = await db.match_proposals.find(
        {"status": {"$in": ["pending_lead", "pending_intern"]}},
    ).to_list(2000)
    updated = 0

    for proposal in proposals:
        team = await db.teams.find_one({"_id": proposal["team_id"]})
        intern = await db.interns.find_one({"_id": proposal["intern_profile_id"]})
        if not team or not intern:
            continue

        score_result = await score_intern_for_team(db, intern, team)
        await db.match_proposals.update_one(
            {"proposal_id": proposal["proposal_id"]},
            {
                "$set": {
                    "match_score": score_result["score"],
                    "match_reason": score_result["reason"],
                    "updated_at": datetime.utcnow(),
                }
            },
        )
        updated += 1

    await log_audit(
        user_id=str(current_user.id),
        action=AuditAction.UPDATE,
        resource_type="matching_scores_recalculated",
        resource_id="bulk",
        details={"updated": updated},
    )
    return {"message": "Scores recalculated", "updated": updated}


@router.get("/proposals")
async def list_proposals(
    limit: int = Query(100, ge=1, le=500),
    current_user=Depends(get_current_user),
    db=Depends(get_db),
):
    query = {}
    if current_user.role == Role.ADMIN:
        pass
    elif current_user.role == Role.TEAM_LEAD:
        team_ids = await db.teams.distinct("_id", {"team_lead_id": str(current_user.id)})
        query["team_id"] = {"$in": team_ids}
    elif current_user.role == Role.INTERN:
        query["intern_user_id"] = str(current_user.id)
    else:
        raise HTTPException(status_code=403, detail="Access denied")

    proposals = await db.match_proposals.find(query).sort("updated_at", -1).limit(limit).to_list(limit)
    return [await _proposal_to_response(db, proposal) for proposal in proposals]
