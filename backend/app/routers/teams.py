from datetime import datetime
from typing import List, Optional
import uuid

from fastapi import APIRouter, Depends, HTTPException, status
from pymongo import ReturnDocument

from app.database import get_db
from app.models import (
    AuditAction,
    Role,
    TeamCreate,
    TeamResponse,
    TeamUpdate,
    TeamWithMembers,
)
from app.services.audit_service import log_audit
from app.services.auth_service import get_current_user

router = APIRouter(prefix="/teams", tags=["teams"])

MAX_TEAMS_PER_INTERN = 3


async def get_current_team_user(current_user=Depends(get_current_user)):
    if current_user.role not in [Role.TEAM_LEAD, Role.ADMIN]:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied",
        )
    return current_user


async def get_admin_user(current_user=Depends(get_current_user)):
    if current_user.role != Role.ADMIN:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only admins can access this endpoint",
        )
    return current_user


async def _team_member_count(db, team_id: str) -> int:
    return await db.memberships.count_documents({"team_id": team_id, "active": True})


async def _validate_team_lead_id(db, team_lead_id: Optional[str]) -> Optional[str]:
    if not team_lead_id:
        return None

    user = await db.users.find_one({"_id": team_lead_id}, {"role": 1})
    if not user:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="team_lead_id does not reference an existing user",
        )
    if user.get("role") != "team_lead":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="team_lead_id must reference a team lead user",
        )
    return team_lead_id


@router.get("/", response_model=List[TeamResponse])
async def list_teams(
    skill: Optional[str] = None,
    current_user=Depends(get_admin_user),
):
    db = get_db()
    query = {}
    if skill:
        query["required_skills.name"] = skill

    teams = await db.teams.find(query).to_list(length=100)
    result = []
    for team in teams:
        team_data = {**team, "id": str(team["_id"])}
        team_data["current_capacity"] = await _team_member_count(db, str(team["_id"]))
        result.append(TeamResponse(**team_data))
    return result


@router.get("/my", response_model=List[TeamResponse])
async def list_my_teams(
    skill: Optional[str] = None,
    current_user=Depends(get_current_team_user),
):
    db = get_db()
    query = {}
    if current_user.role == Role.TEAM_LEAD:
        query["team_lead_id"] = str(current_user.id)
    if skill:
        query["required_skills.name"] = skill

    teams = await db.teams.find(query).to_list(length=100)
    result = []
    for team in teams:
        team_data = {**team, "id": str(team["_id"])}
        team_data["current_capacity"] = await _team_member_count(db, str(team["_id"]))
        result.append(TeamResponse(**team_data))
    return result


@router.post("/", response_model=TeamResponse)
async def create_team(
    team_data: TeamCreate,
    current_user=Depends(get_current_team_user),
):
    if current_user.role != Role.ADMIN:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only admins can create teams",
        )

    db = get_db()
    now = datetime.utcnow()
    validated_lead_id = await _validate_team_lead_id(db, team_data.team_lead_id)
    team_doc = {
        "_id": str(uuid.uuid4()),
        **team_data.model_dump(),
        "team_lead_id": validated_lead_id,
        "member_ids": [],
        "status": "active",
        "created_at": now,
        "updated_at": now,
    }

    await db.teams.insert_one(team_doc)
    await log_audit(
        user_id=str(current_user.id),
        action=AuditAction.CREATE,
        resource_type="team",
        resource_id=team_doc["_id"],
        details={"name": team_data.name},
    )

    return TeamResponse(**{**team_doc, "id": team_doc["_id"], "current_capacity": 0})


@router.get("/{team_id}", response_model=TeamWithMembers)
async def get_team(
    team_id: str,
    current_user=Depends(get_current_user),
):
    db = get_db()
    team = await db.teams.find_one({"_id": team_id})
    if not team:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Team not found",
        )
    if current_user.role == Role.TEAM_LEAD:
        if team.get("team_lead_id") != str(current_user.id):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Not authorized to view this team",
            )
    elif current_user.role == Role.INTERN:
        membership = await db.memberships.find_one(
            {"team_id": team_id, "intern_id": str(current_user.id), "active": True}
        )
        if not membership:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Intern can only view teams they belong to",
            )
    elif current_user.role != Role.ADMIN:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied",
        )

    memberships = await db.memberships.find(
        {"team_id": team_id, "active": True},
        {"_id": 0},
    ).to_list(length=200)

    members = []
    for membership in memberships:
        user_id = membership.get("intern_id")
        user = await db.users.find_one({"_id": user_id})
        intern = await db.interns.find_one({"user_id": user_id})
        if not user:
            continue
        members.append(
            {
                "user_id": user_id,
                "intern_profile_id": str(intern.get("_id")) if intern else None,
                "full_name": user.get("full_name"),
                "email": user.get("email"),
                "skills": intern.get("skills", []) if intern else [],
                "status": intern.get("status", "unknown") if intern else "unknown",
                "joined_at": membership.get("assigned_at"),
                "assignment_type": membership.get("type", "manual"),
            }
        )

    team_data = {**team, "id": str(team["_id"])}
    team_data["current_capacity"] = len(members)
    team_data["members"] = members
    return TeamWithMembers(**team_data)


@router.put("/{team_id}", response_model=TeamResponse)
async def update_team(
    team_id: str,
    updates: TeamUpdate,
    current_user=Depends(get_current_team_user),
):
    db = get_db()
    team = await db.teams.find_one({"_id": team_id})
    if not team:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Team not found",
        )

    if current_user.role != Role.ADMIN and team.get("team_lead_id") != str(current_user.id):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not authorized to update this team",
        )

    update_data = updates.model_dump(exclude_unset=True)
    if "team_lead_id" in update_data:
        update_data["team_lead_id"] = await _validate_team_lead_id(db, update_data.get("team_lead_id"))
    update_data["updated_at"] = datetime.utcnow()

    updated = await db.teams.find_one_and_update(
        {"_id": team_id},
        {"$set": update_data},
        return_document=ReturnDocument.AFTER,
    )
    if not updated:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Team not found",
        )

    await log_audit(
        user_id=str(current_user.id),
        action=AuditAction.UPDATE,
        resource_type="team",
        resource_id=team_id,
        details=update_data,
    )

    return TeamResponse(
        **{
            **updated,
            "id": str(updated["_id"]),
            "current_capacity": await _team_member_count(db, team_id),
        }
    )


@router.post("/{team_id}/members/{intern_id}")
async def add_member(
    team_id: str,
    intern_id: str,
    current_user=Depends(get_current_team_user),
):
    db = get_db()
    team = await db.teams.find_one({"_id": team_id})
    if not team:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Team not found",
        )

    if current_user.role != Role.ADMIN and team.get("team_lead_id") != str(current_user.id):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not authorized to add members to this team",
        )

    intern = await db.interns.find_one({"_id": intern_id})
    if not intern:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Intern not found",
        )

    current_capacity = await _team_member_count(db, team_id)
    if current_capacity >= team.get("max_capacity", 10):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Team is at full capacity",
        )

    existing_in_this_team = await db.memberships.find_one(
        {"team_id": team_id, "intern_id": intern["user_id"], "active": True}
    )
    if existing_in_this_team:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Intern is already a member of this specific team",
        )

    total_teams = await db.memberships.count_documents(
        {"intern_id": intern["user_id"], "active": True}
    )
    if total_teams >= MAX_TEAMS_PER_INTERN:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Intern is already in {total_teams} teams (max: {MAX_TEAMS_PER_INTERN})",
        )

    membership_id = str(uuid.uuid4())
    await db.memberships.insert_one(
        {
            "membership_id": membership_id,
            "team_id": team_id,
            "intern_id": intern["user_id"],
            "assigned_by": str(current_user.id),
            "type": "manual",
            "active": True,
            "assigned_at": datetime.utcnow(),
            "created_at": datetime.utcnow(),
        }
    )

    # Backward compatibility with phase-1 fields.
    await db.teams.update_one({"_id": team_id}, {"$addToSet": {"member_ids": intern_id}})
    await db.interns.update_one(
        {"_id": intern_id},
        {"$set": {"status": "assigned", "team_id": team_id, "updated_at": datetime.utcnow()}},
    )

    await log_audit(
        user_id=str(current_user.id),
        action=AuditAction.UPDATE,
        resource_type="team_membership",
        resource_id=membership_id,
        details={"team_id": team_id, "intern_id": intern_id},
    )
    return {"message": "Intern added to team successfully", "membership_id": membership_id}


@router.delete("/{team_id}/members/{intern_id}")
async def remove_member(
    team_id: str,
    intern_id: str,
    current_user=Depends(get_current_team_user),
):
    db = get_db()
    team = await db.teams.find_one({"_id": team_id})
    if not team:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Team not found",
        )

    if current_user.role != Role.ADMIN and team.get("team_lead_id") != str(current_user.id):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not authorized to remove members from this team",
        )

    intern = await db.interns.find_one({"_id": intern_id})
    if not intern:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Intern not found",
        )

    membership = await db.memberships.find_one_and_update(
        {"team_id": team_id, "intern_id": intern["user_id"], "active": True},
        {"$set": {"active": False, "removed_at": datetime.utcnow()}},
        return_document=ReturnDocument.AFTER,
    )
    if not membership:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Active membership not found",
        )

    await db.teams.update_one({"_id": team_id}, {"$pull": {"member_ids": intern_id}})
    remaining_membership = await db.memberships.find_one(
        {"intern_id": intern["user_id"], "active": True},
        {"team_id": 1},
    )
    await db.interns.update_one(
        {"_id": intern_id},
        {
            "$set": {
                "status": "assigned" if remaining_membership else "available",
                "team_id": remaining_membership.get("team_id") if remaining_membership else None,
                "updated_at": datetime.utcnow(),
            }
        },
    )

    await log_audit(
        user_id=str(current_user.id),
        action=AuditAction.UPDATE,
        resource_type="team_membership",
        resource_id=membership["membership_id"],
        details={"team_id": team_id, "intern_id": intern_id, "active": False},
    )

    return {"message": "Intern removed from team successfully"}


@router.delete("/{team_id}")
async def delete_team(
    team_id: str,
    current_user=Depends(get_current_team_user),
):
    if current_user.role != Role.ADMIN:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only admins can delete teams",
        )

    db = get_db()
    team = await db.teams.find_one({"_id": team_id})
    if not team:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Team not found")

    active_members = await db.memberships.count_documents({"team_id": team_id, "active": True})
    if active_members > 0:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cannot delete team with active members. Remove members first.",
        )

    await db.memberships.delete_many({"team_id": team_id, "active": False})
    await db.teams.delete_one({"_id": team_id})

    await log_audit(
        user_id=str(current_user.id),
        action=AuditAction.DELETE,
        resource_type="team",
        resource_id=team_id,
        details={"name": team.get("name"), "status": "deleted"},
    )
    return {"message": "Team deleted successfully"}


@router.get("/intern/{intern_id}/teams")
async def get_intern_teams(
    intern_id: str,
    current_user=Depends(get_current_user),
):
    db = get_db()
    if current_user.role == Role.INTERN and str(current_user.id) != intern_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Cannot view another intern's teams",
        )

    memberships = await db.memberships.find(
        {"intern_id": intern_id, "active": True},
        {"_id": 0},
    ).to_list(20)
    result = []
    for membership in memberships:
        team = await db.teams.find_one({"_id": membership["team_id"]}, {"_id": 0})
        if not team:
            continue
        team["joined_at"] = membership.get("assigned_at")
        team["assignment_type"] = membership.get("type", "manual")
        result.append(team)
    return {"teams": result, "count": len(result)}
