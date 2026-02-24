import csv
import io
from datetime import datetime
from typing import Literal

ExportType = Literal["interns", "teams", "placements", "audit", "recommendations"]


async def generate_csv(db, export_type: ExportType, filters: dict | None = None) -> tuple[str, str]:
    """
    Returns (csv_content_string, suggested_filename)
    """
    filters = filters or {}
    rows = []
    filename = f"{export_type}_{datetime.utcnow().strftime('%Y%m%d_%H%M%S')}.csv"

    if export_type == "interns":
        profiles = await db.interns.find({}, {"_id": 0}).to_list(1000)
        for profile in profiles:
            user = await db.users.find_one({"_id": profile["user_id"]}, {"full_name": 1, "email": 1})
            rows.append(
                {
                    "user_id": profile["user_id"],
                    "name": user.get("full_name", "") if user else "",
                    "email": user.get("email", "") if user else "",
                    "domain": profile.get("domain", ""),
                    "experience_level": profile.get("experience_level", ""),
                    "profile_status": profile.get("profile_status", ""),
                    "skill_count": len(profile.get("skills", [])),
                    "skills": "|".join(s["name"] for s in profile.get("skills", [])),
                }
            )
        headers = [
            "user_id",
            "name",
            "email",
            "domain",
            "experience_level",
            "profile_status",
            "skill_count",
            "skills",
        ]

    elif export_type == "teams":
        teams = await db.teams.find({}).to_list(500)
        for team in teams:
            team_id = str(team.get("_id", team.get("team_id", "")))
            count = await db.memberships.count_documents({"team_id": team_id, "active": True})
            rows.append(
                {
                    "team_id": team_id,
                    "name": team.get("name"),
                    "domain": team.get("domain", ""),
                    "capacity": team.get("max_capacity", 0),
                    "member_count": count,
                    "required_skills": "|".join(s["name"] for s in team.get("required_skills", [])),
                    "lead_user_id": team.get("team_lead_id"),
                }
            )
        headers = [
            "team_id",
            "name",
            "domain",
            "capacity",
            "member_count",
            "required_skills",
            "lead_user_id",
        ]

    elif export_type == "placements":
        memberships = await db.memberships.find({"active": True}, {"_id": 0}).to_list(2000)
        for membership in memberships:
            assigned_at = membership.get("assigned_at")
            rows.append(
                {
                    "membership_id": membership.get("membership_id"),
                    "team_id": membership.get("team_id"),
                    "intern_id": membership.get("intern_id"),
                    "assigned_by": membership.get("assigned_by"),
                    "type": membership.get("type", "manual"),
                    "assigned_at": assigned_at.isoformat() if hasattr(assigned_at, "isoformat") else str(assigned_at),
                }
            )
        headers = ["membership_id", "team_id", "intern_id", "assigned_by", "type", "assigned_at"]

    elif export_type == "recommendations":
        recs = await db.recommendations.find({}, {"_id": 0}).to_list(2000)
        for recommendation in recs:
            rows.append(
                {
                    "rec_id": recommendation.get("rec_id"),
                    "intern_id": recommendation.get("intern_id"),
                    "status": recommendation.get("status", "pending"),
                    "decided_by": recommendation.get("decided_by", ""),
                    "decided_at": str(recommendation.get("decided_at", "")),
                    "team_count": len(recommendation.get("ranked_teams", recommendation.get("candidate_teams", []))),
                }
            )
        headers = ["rec_id", "intern_id", "status", "decided_by", "decided_at", "team_count"]

    elif export_type == "audit":
        logs = (
            await db.audit_logs.find(filters, {"_id": 0})
            .sort("created_at", -1)
            .limit(5000)
            .to_list(5000)
        )
        for log in logs:
            rows.append(
                {
                    "event_id": log.get("event_id", ""),
                    "actor": log.get("actor", log.get("user_id", "")),
                    "action": log.get("action", ""),
                    "target_type": log.get("target_type", log.get("resource_type", "")),
                    "target_id": log.get("target_id", log.get("resource_id", "")),
                    "created_at": str(log.get("created_at", "")),
                }
            )
        headers = ["event_id", "actor", "action", "target_type", "target_id", "created_at"]

    else:
        headers = []

    output = io.StringIO()
    writer = csv.DictWriter(output, fieldnames=headers, extrasaction="ignore")
    writer.writeheader()
    writer.writerows(rows)
    return output.getvalue(), filename
