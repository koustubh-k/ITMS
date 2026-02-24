from datetime import datetime
import uuid

from app.services.audit_service import log_event
from app.services.matching_service import get_ai_recommendations, rules_filter


async def run_batch_matching(db, triggered_by: str) -> dict:
    """
    Fully autonomous: finds unplaced interns with verified profiles,
    runs AI matching for each, queues all as pending recommendations.
    """
    job_id = str(uuid.uuid4())
    started_at = datetime.utcnow()

    await db.agent_jobs.insert_one(
        {
            "job_id": job_id,
            "type": "batch_match",
            "status": "running",
            "triggered_by": triggered_by,
            "created_at": started_at,
            "result": None,
        }
    )

    try:
        placed_intern_ids = await db.memberships.distinct("intern_id", {"active": True})
        unplaced_profiles = await db.interns.find(
            {
                "user_id": {"$nin": placed_intern_ids},
                "profile_status": "verified",
            }
        ).to_list(500)

        if not unplaced_profiles:
            await db.agent_jobs.update_one(
                {"job_id": job_id},
                {
                    "$set": {
                        "status": "completed",
                        "result": {"processed": 0, "message": "No unplaced verified interns found"},
                        "completed_at": datetime.utcnow(),
                    }
                },
            )
            return {"job_id": job_id, "processed": 0}

        all_teams = await db.teams.find({"status": {"$ne": "archived"}}).to_list(200)
        for team in all_teams:
            team["current_count"] = await db.memberships.count_documents(
                {"team_id": str(team["_id"]), "active": True}
            )

        results = {"processed": 0, "matched": 0, "no_match": 0, "errors": 0, "rec_ids": []}
        for profile in unplaced_profiles:
            try:
                candidates = await rules_filter(profile, all_teams)
                if not candidates:
                    results["no_match"] += 1
                    results["processed"] += 1
                    continue

                ai_result = await get_ai_recommendations(profile, candidates[:5])
                rec_id = str(uuid.uuid4())
                await db.recommendations.insert_one(
                    {
                        "rec_id": rec_id,
                        "intern_id": profile["user_id"],
                        "candidate_teams": [str(t["_id"]) for t in candidates],
                        "ranked_teams": ai_result.get("ranked_teams", []),
                        "summary": ai_result.get("summary", ""),
                        "status": "pending",
                        "requested_by": "system-batch",
                        "batch_job_id": job_id,
                        "created_at": datetime.utcnow(),
                    }
                )
                results["rec_ids"].append(rec_id)
                results["matched"] += 1
                results["processed"] += 1
            except Exception:
                results["errors"] += 1
                results["processed"] += 1

        admins = await db.users.find({"role": "admin"}, {"_id": 1}).to_list(20)
        for admin in admins:
            await db.notifications.insert_one(
                {
                    "notification_id": str(uuid.uuid4()),
                    "user_id": admin["_id"],
                    "message": (
                        f"Batch matching complete: {results['matched']} interns matched, "
                        f"{results['no_match']} unmatched. Review pending recommendations."
                    ),
                    "type": "batch-complete",
                    "read": False,
                    "created_at": datetime.utcnow(),
                }
            )

        await db.agent_jobs.update_one(
            {"job_id": job_id},
            {"$set": {"status": "completed", "result": results, "completed_at": datetime.utcnow()}},
        )
        await log_event(db, triggered_by, "BATCH_MATCH_COMPLETE", "agent_job", job_id, results)
        return {"job_id": job_id, **results}

    except Exception as exc:
        await db.agent_jobs.update_one(
            {"job_id": job_id},
            {
                "$set": {
                    "status": "failed",
                    "result": {"error": str(exc)},
                    "completed_at": datetime.utcnow(),
                }
            },
        )
        raise


async def run_skill_gap_scan(db, triggered_by: str) -> dict:
    """
    Autonomous agent: scans all teams for skill gaps and notifies team leads.
    """
    job_id = str(uuid.uuid4())
    await db.agent_jobs.insert_one(
        {
            "job_id": job_id,
            "type": "skill_scan",
            "status": "running",
            "triggered_by": triggered_by,
            "created_at": datetime.utcnow(),
            "result": None,
        }
    )

    teams = await db.teams.find({"status": {"$ne": "archived"}}).to_list(200)
    gap_reports = []
    for team in teams:
        team_id = str(team["_id"])
        memberships = await db.memberships.find({"team_id": team_id, "active": True}).to_list(100)
        covered = set()
        for membership in memberships:
            profile = await db.interns.find_one({"user_id": membership["intern_id"]})
            if profile:
                covered.update([s["name"].lower() for s in profile.get("skills", []) if s.get("name")])

        required = {s["name"].lower() for s in team.get("required_skills", []) if s.get("name")}
        gaps = sorted(required - covered)
        if not gaps:
            continue

        gap_reports.append(
            {
                "team_id": team_id,
                "team_name": team.get("name"),
                "gaps": gaps,
                "coverage_percent": round((len(required) - len(gaps)) / max(len(required), 1) * 100),
            }
        )
        if team.get("team_lead_id"):
            await db.notifications.insert_one(
                {
                    "notification_id": str(uuid.uuid4()),
                    "user_id": team["team_lead_id"],
                    "message": (
                        f"Team '{team.get('name', '')}' is missing skills: {', '.join(gaps)}. "
                        "Consider running AI matching."
                    ),
                    "type": "skill-gap",
                    "read": False,
                    "payload": {"gaps": gaps, "team_id": team_id},
                    "created_at": datetime.utcnow(),
                }
            )

    result = {"teams_scanned": len(teams), "teams_with_gaps": len(gap_reports), "gaps": gap_reports}
    await db.agent_jobs.update_one(
        {"job_id": job_id},
        {"$set": {"status": "completed", "result": result, "completed_at": datetime.utcnow()}},
    )
    await log_event(db, triggered_by, "SKILL_SCAN_COMPLETE", "agent_job", job_id, result)
    return {"job_id": job_id, **result}
