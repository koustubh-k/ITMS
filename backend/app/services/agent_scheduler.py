from datetime import datetime, timedelta
import uuid

from groq import AsyncGroq

from app.config import settings
from app.database import get_db
from app.services.batch_service import run_batch_matching, run_skill_gap_scan
from app.services.skill_service import ai_infer_skill_growth

try:
    from apscheduler.schedulers.asyncio import AsyncIOScheduler
    from apscheduler.triggers.cron import CronTrigger

    APSCHEDULER_AVAILABLE = True
except ModuleNotFoundError:
    APSCHEDULER_AVAILABLE = False

    class AsyncIOScheduler:  # type: ignore[override]
        def __init__(self):
            self.running = False

        def add_job(self, *args, **kwargs):
            return None

        def start(self):
            self.running = False

        def shutdown(self, wait: bool = False):
            self.running = False

    class CronTrigger:  # type: ignore[override]
        def __init__(self, *args, **kwargs):
            pass

scheduler = AsyncIOScheduler()
groq_client = AsyncGroq(api_key=settings.GROQ_API_KEY)


async def scheduled_batch_match():
    db = get_db()
    if db is not None:
        await run_batch_matching(db, triggered_by="scheduler")


async def scheduled_skill_scan():
    db = get_db()
    if db is not None:
        await run_skill_gap_scan(db, triggered_by="scheduler")


async def scheduled_skill_inference():
    db = get_db()
    if db is None:
        return
    placed_interns = await db.memberships.distinct("intern_id", {"active": True})
    for intern_id in placed_interns:
        await ai_infer_skill_growth(db, groq_client, intern_id)


async def scheduled_alert_scan():
    db = get_db()
    if db is None:
        return

    alerts = []
    cutoff = datetime.utcnow() - timedelta(days=7)
    stale_submitted = await db.interns.count_documents(
        {"profile_status": "submitted", "updated_at": {"$lt": cutoff}}
    )
    if stale_submitted > 0:
        alerts.append(
            f"{stale_submitted} intern profile(s) submitted more than 7 days ago are still unverified."
        )

    teams = await db.teams.find({}).to_list(200)
    full_teams = 0
    for team in teams:
        team_id = str(team["_id"])
        count = await db.memberships.count_documents({"team_id": team_id, "active": True})
        if count >= team.get("max_capacity", 10):
            full_teams += 1
    if full_teams > 0:
        alerts.append(f"{full_teams} team(s) are currently at full capacity.")

    rec_cutoff = datetime.utcnow() - timedelta(days=3)
    stale_recs = await db.recommendations.count_documents(
        {"status": "pending", "created_at": {"$lt": rec_cutoff}}
    )
    if stale_recs > 0:
        alerts.append(f"{stale_recs} AI recommendation(s) have been pending for more than 3 days.")

    if not alerts:
        return

    admins = await db.users.find({"role": "admin"}, {"_id": 1}).to_list(20)
    for admin in admins:
        for alert_msg in alerts:
            await db.notifications.insert_one(
                {
                    "notification_id": str(uuid.uuid4()),
                    "user_id": admin["_id"],
                    "message": alert_msg,
                    "type": "system-alert",
                    "read": False,
                    "created_at": datetime.utcnow(),
                }
            )


async def generate_weekly_digest(db, groq: AsyncGroq) -> str:
    total_interns = await db.users.count_documents({"role": "intern"})
    total_teams = await db.teams.count_documents({})
    new_placements = await db.memberships.count_documents(
        {"assigned_at": {"$gte": datetime.utcnow() - timedelta(days=7)}}
    )
    pending_recs = await db.recommendations.count_documents({"status": "pending"})
    ai_accepted = await db.recommendations.count_documents({"status": "accepted"})
    ai_overridden = await db.recommendations.count_documents({"status": "overridden"})

    prompt = f"""Write a concise weekly operations digest for an intern management platform admin.

Stats this week:
- Total interns: {total_interns}
- Total teams: {total_teams}
- New placements this week: {new_placements}
- Pending AI recommendations: {pending_recs}
- AI recommendations accepted: {ai_accepted}
- AI recommendations overridden: {ai_overridden}

Write 3-4 sentences with practical follow-up guidance."""

    try:
        response = await groq.chat.completions.create(
            model="llama-3.3-70b-versatile",
            messages=[{"role": "user", "content": prompt}],
            temperature=0.5,
            max_tokens=280,
        )
        return response.choices[0].message.content.strip()
    except Exception:
        return (
            "Weekly digest: monitor pending recommendations and capacity saturation; "
            "review teams with slow decisions and prioritize unplaced verified interns."
        )


async def scheduled_weekly_digest():
    db = get_db()
    if db is None:
        return
    digest = await generate_weekly_digest(db, groq_client)
    admins = await db.users.find({"role": "admin"}, {"_id": 1}).to_list(20)
    for admin in admins:
        await db.notifications.insert_one(
            {
                "notification_id": str(uuid.uuid4()),
                "user_id": admin["_id"],
                "message": f"Weekly Digest: {digest}",
                "type": "weekly-digest",
                "read": False,
                "created_at": datetime.utcnow(),
            }
        )


def start_scheduler():
    if not APSCHEDULER_AVAILABLE:
        return

    if scheduler.running:
        return

    scheduler.add_job(scheduled_batch_match, CronTrigger(day_of_week="mon", hour=8, minute=0))
    scheduler.add_job(scheduled_skill_scan, CronTrigger(day_of_week="wed", hour=9, minute=0))
    scheduler.add_job(scheduled_skill_inference, CronTrigger(day_of_week="sun", hour=2, minute=0))
    scheduler.add_job(scheduled_alert_scan, CronTrigger(hour=7, minute=0))
    scheduler.add_job(scheduled_weekly_digest, CronTrigger(day_of_week="fri", hour=17, minute=0))
    scheduler.start()
