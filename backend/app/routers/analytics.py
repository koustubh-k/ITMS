from datetime import datetime, timedelta

from fastapi import APIRouter, Depends, HTTPException, status

from app.database import get_db
from app.models import Role
from app.services.auth_service import get_current_user, require_role

router = APIRouter(prefix="/analytics", tags=["analytics"])


async def get_analytics_user(current_user=Depends(get_current_user)):
    if current_user.role not in [Role.TEAM_LEAD, Role.ADMIN]:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied")
    return current_user


@router.get("/dashboard")
async def get_dashboard_stats(current_user=Depends(get_analytics_user)):
    db = get_db()

    if current_user.role == Role.TEAM_LEAD:
        teams = await db.teams.find({"team_lead_id": str(current_user.id)}).to_list(length=100)
        team_ids = [str(team["_id"]) for team in teams]
        team_member_ids = await db.memberships.distinct("intern_id", {"team_id": {"$in": team_ids}, "active": True})
        total_interns = len(team_member_ids)
        total_teams = len(teams)
        available_interns = await db.interns.count_documents({"status": "available"})
        assigned_interns = await db.memberships.count_documents({"team_id": {"$in": team_ids}, "active": True})
    else:
        total_interns = await db.interns.count_documents({})
        total_teams = await db.teams.count_documents({})
        available_interns = await db.interns.count_documents({"status": "available"})
        assigned_interns = await db.interns.count_documents({"status": "assigned"})

    team_query = {"team_lead_id": str(current_user.id)} if current_user.role == Role.TEAM_LEAD else {}
    teams = await db.teams.find(team_query).to_list(length=100)
    team_stats = []
    for team in teams:
        team_id = str(team["_id"])
        current = await db.memberships.count_documents({"team_id": team_id, "active": True})
        max_cap = team.get("max_capacity", 10)
        team_stats.append(
            {
                "team_id": team_id,
                "team_name": team.get("name"),
                "current": current,
                "max": max_cap,
                "utilization": round((current / max_cap) * 100, 1) if max_cap > 0 else 0,
            }
        )

    proposal_query = {} if current_user.role == Role.ADMIN else {"team_id": {"$in": [str(team["_id"]) for team in teams]}}
    pending_lead = await db.match_proposals.count_documents({**proposal_query, "status": "pending_lead"})
    pending_intern = await db.match_proposals.count_documents({**proposal_query, "status": "pending_intern"})
    accepted_recent = await db.match_proposals.count_documents(
        {**proposal_query, "status": "accepted", "accepted_at": {"$gte": datetime.utcnow() - timedelta(days=7)}}
    )

    recent_logs = await db.audit_logs.find().sort("created_at", -1).limit(10).to_list(length=10)
    return {
        "summary": {
            "total_interns": total_interns,
            "total_teams": total_teams,
            "available_interns": available_interns,
            "assigned_interns": assigned_interns,
            "assignment_rate": round((assigned_interns / total_interns) * 100, 1) if total_interns > 0 else 0,
            "pending_lead_approvals": pending_lead,
            "pending_intern_approvals": pending_intern,
            "accepted_last_7_days": accepted_recent,
            "led_teams": total_teams if current_user.role == Role.TEAM_LEAD else None,
            "open_slots": sum(max(team.get("max", 0) - team.get("current", 0), 0) for team in team_stats),
        },
        "team_stats": team_stats,
        "recent_activity": [
            {
                "action": log.get("action"),
                "resource_type": log.get("resource_type", log.get("target_type")),
                "created_at": log.get("created_at").isoformat() if log.get("created_at") else None,
            }
            for log in recent_logs
        ],
    }


@router.get("/workflow")
async def workflow_stats(current_user=Depends(get_analytics_user), db=Depends(get_db)):
    if current_user.role == Role.TEAM_LEAD:
        team_ids = await db.teams.distinct("_id", {"team_lead_id": str(current_user.id)})
        proposal_filter = {"team_id": {"$in": team_ids}}
    else:
        proposal_filter = {}

    resumes_parsed_30d = await db.resume_parses.count_documents(
        {"parsed_at": {"$gte": datetime.utcnow() - timedelta(days=30)}}
    )
    pending_lead = await db.match_proposals.count_documents({**proposal_filter, "status": "pending_lead"})
    pending_intern = await db.match_proposals.count_documents({**proposal_filter, "status": "pending_intern"})
    accepted_30d = await db.match_proposals.count_documents(
        {**proposal_filter, "status": "accepted", "accepted_at": {"$gte": datetime.utcnow() - timedelta(days=30)}}
    )

    active_memberships_filter = proposal_filter if proposal_filter else {}
    active_memberships = await db.memberships.count_documents({**active_memberships_filter, "active": True})

    return {
        "resume_parsed_30d": resumes_parsed_30d,
        "pending_lead_approvals": pending_lead,
        "pending_intern_approvals": pending_intern,
        "accepted_matches_30d": accepted_30d,
        "active_memberships": active_memberships,
    }


@router.get("/skills")
async def get_skills_analysis(current_user=Depends(get_analytics_user)):
    db = get_db()
    interns = await db.interns.find({}).to_list(length=500)

    skill_counts = {}
    for intern in interns:
        for skill in intern.get("skills", []):
            skill_name = skill.get("name", "Unknown")
            if skill_name not in skill_counts:
                skill_counts[skill_name] = {"count": 0, "proficiency": {}}
            skill_counts[skill_name]["count"] += 1

            prof = skill.get("proficiency", "beginner")
            skill_counts[skill_name]["proficiency"][prof] = (
                skill_counts[skill_name]["proficiency"].get(prof, 0) + 1
            )

    teams = await db.teams.find({}).to_list(length=200)
    required_skills = {}
    for team in teams:
        for skill in team.get("required_skills", []):
            skill_name = skill.get("name", "Unknown")
            required_skills[skill_name] = required_skills.get(skill_name, 0) + 1
    return {"available_skills": skill_counts, "required_skills": required_skills}


@router.get("/trends")
async def get_trends(days: int = 30, current_user=Depends(get_analytics_user)):
    db = get_db()
    start_date = datetime.utcnow() - timedelta(days=days)
    logs = await db.audit_logs.find({"created_at": {"$gte": start_date}}).to_list(length=2000)

    daily_counts = {}
    for log in logs:
        created_at = log.get("created_at")
        if not created_at:
            continue
        key = created_at.strftime("%Y-%m-%d")
        if key not in daily_counts:
            daily_counts[key] = {"logins": 0, "matches": 0, "creations": 0}
        action = log.get("action", "")
        if action == "login":
            daily_counts[key]["logins"] += 1
        elif action == "match":
            daily_counts[key]["matches"] += 1
        elif action == "create":
            daily_counts[key]["creations"] += 1
    return {"period_days": days, "daily_trends": daily_counts}


@router.get("/multi-team-stats")
async def multi_team_stats(current_user=Depends(require_role("admin")), db=Depends(get_db)):
    pipeline = [
        {"$match": {"active": True}},
        {"$group": {"_id": "$intern_id", "teamCount": {"$sum": 1}}},
        {
            "$group": {
                "_id": None,
                "avgTeamsPerIntern": {"$avg": "$teamCount"},
                "multiTeamInterns": {"$sum": {"$cond": [{"$gt": ["$teamCount", 1]}, 1, 0]}},
                "singleTeamInterns": {"$sum": {"$cond": [{"$eq": ["$teamCount", 1]}, 1, 0]}},
            }
        },
    ]
    result = await db.memberships.aggregate(pipeline).to_list(1)
    data = result[0] if result else {"avgTeamsPerIntern": 0, "multiTeamInterns": 0, "singleTeamInterns": 0}
    placed_count = await db.memberships.distinct("intern_id", {"active": True})
    total_interns = await db.interns.count_documents({})
    data["unplacedInterns"] = max(total_interns - len(placed_count), 0)
    return data


@router.get("/overview")
async def overview_stats(current_user=Depends(require_role("admin")), db=Depends(get_db)):
    total_interns = await db.interns.count_documents({})
    total_teams = await db.teams.count_documents({})
    available_interns = await db.interns.count_documents({"status": "available"})
    assigned_interns = await db.interns.count_documents({"status": "assigned"})
    pending_lead = await db.match_proposals.count_documents({"status": "pending_lead"})
    pending_intern = await db.match_proposals.count_documents({"status": "pending_intern"})
    accepted_7d = await db.match_proposals.count_documents(
        {"status": "accepted", "accepted_at": {"$gte": datetime.utcnow() - timedelta(days=7)}}
    )
    return {
        "summary": {
            "total_interns": total_interns,
            "total_teams": total_teams,
            "available_interns": available_interns,
            "assigned_interns": assigned_interns,
            "assignment_rate": round((assigned_interns / total_interns) * 100, 1) if total_interns else 0,
            "pending_lead_approvals": pending_lead,
            "pending_intern_approvals": pending_intern,
            "accepted_last_7_days": accepted_7d,
        }
    }


@router.get("/interns")
async def intern_analytics(current_user=Depends(require_role("admin")), db=Depends(get_db)):
    total = await db.interns.count_documents({})
    by_status = {
        "available": await db.interns.count_documents({"status": "available"}),
        "assigned": await db.interns.count_documents({"status": "assigned"}),
        "onboarding": await db.interns.count_documents({"status": "onboarding"}),
        "inactive": await db.interns.count_documents({"status": "inactive"}),
    }
    by_profile = {
        "draft": await db.interns.count_documents({"profile_status": "draft"}),
        "submitted": await db.interns.count_documents({"profile_status": "submitted"}),
        "verified": await db.interns.count_documents({"profile_status": "verified"}),
    }

    pipeline = [
        {"$unwind": "$skills"},
        {"$group": {"_id": "$skills.name", "count": {"$sum": 1}}},
        {"$sort": {"count": -1}},
        {"$limit": 15},
    ]
    top_skills = await db.interns.aggregate(pipeline).to_list(15)

    return {
        "total": total,
        "status_breakdown": by_status,
        "profile_breakdown": by_profile,
        "top_skills": [{"skill": row["_id"], "count": row["count"]} for row in top_skills if row.get("_id")],
    }


@router.get("/teams")
async def team_analytics(current_user=Depends(require_role("admin")), db=Depends(get_db)):
    teams = await db.teams.find({}).to_list(length=200)
    rows = []
    for team in teams:
        team_id = str(team["_id"])
        active_members = await db.memberships.count_documents({"team_id": team_id, "active": True})
        pending_lead = await db.match_proposals.count_documents({"team_id": team_id, "status": "pending_lead"})
        pending_intern = await db.match_proposals.count_documents({"team_id": team_id, "status": "pending_intern"})
        max_capacity = team.get("max_capacity", 10)
        rows.append(
            {
                "team_id": team_id,
                "name": team.get("name"),
                "lead_user_id": team.get("team_lead_id"),
                "active_members": active_members,
                "max_capacity": max_capacity,
                "utilization": round((active_members / max_capacity) * 100, 1) if max_capacity else 0,
                "pending_lead_approvals": pending_lead,
                "pending_intern_approvals": pending_intern,
            }
        )

    rows.sort(key=lambda row: row["utilization"], reverse=True)
    return {"teams": rows, "count": len(rows)}
