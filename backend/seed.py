"""
ITMS Phase 2 seed script.

Creates demo users/teams/interns with Indian-style names.
Universal password for every account: password@123
"""

import asyncio
from datetime import datetime, timedelta
import random
import uuid

import bcrypt

from app.database import close_mongo_connection, connect_to_mongo, get_db

UNIVERSAL_PASSWORD = "password@123"
MAX_BCRYPT_PASSWORD_BYTES = 72

FIRST_NAMES = [
    "Aarav",
    "Aadhya",
    "Vihaan",
    "Ananya",
    "Ishaan",
    "Diya",
    "Arjun",
    "Kavya",
    "Reyansh",
    "Myra",
    "Kabir",
    "Priya",
    "Rohan",
    "Sneha",
    "Neel",
    "Tara",
    "Yash",
    "Ira",
    "Aditya",
    "Nisha",
]

LAST_NAMES = [
    "Sharma",
    "Patel",
    "Singh",
    "Gupta",
    "Mehta",
    "Reddy",
    "Iyer",
    "Nair",
    "Khanna",
    "Bose",
]

SKILLS_POOL = [
    "Python",
    "FastAPI",
    "React",
    "TypeScript",
    "MongoDB",
    "SQL",
    "Docker",
    "AWS",
    "Node.js",
    "Data Analysis",
    "Machine Learning",
    "Kubernetes",
    "CI/CD",
    "Linux",
]

TEAMS = [
    {
        "name": "Backend Core",
        "domain": "Backend",
        "required_skills": ["Python", "FastAPI", "MongoDB"],
    },
    {
        "name": "Frontend Experience",
        "domain": "Frontend",
        "required_skills": ["React", "TypeScript", "Node.js"],
    },
    {
        "name": "Data Intelligence",
        "domain": "Data Science",
        "required_skills": ["Python", "Data Analysis", "Machine Learning"],
    },
    {
        "name": "DevOps Reliability",
        "domain": "DevOps",
        "required_skills": ["Docker", "Kubernetes", "CI/CD"],
    },
    {
        "name": "Cloud Platform",
        "domain": "Cloud",
        "required_skills": ["AWS", "Linux", "Python"],
    },
]


def hashed(password: str) -> str:
    encoded = password.encode("utf-8")
    if len(encoded) > MAX_BCRYPT_PASSWORD_BYTES:
        raise ValueError("Password cannot be longer than 72 bytes.")
    return bcrypt.hashpw(encoded, bcrypt.gensalt()).decode("utf-8")


def make_skills() -> list[dict]:
    count = random.randint(3, 6)
    picked = random.sample(SKILLS_POOL, count)
    levels = ["beginner", "intermediate", "advanced"]
    return [{"name": skill, "proficiency": random.choice(levels)} for skill in picked]


async def reset_collections(db):
    collections = [
        "users",
        "interns",
        "teams",
        "memberships",
        "notifications",
        "audit_logs",
        "skill_history",
        "resume_parses",
        "agent_jobs",
        "agent_memory",
        "csv_exports",
        "recommendations",
        "match_proposals",
        "skill_questionnaires",
    ]
    for name in collections:
        await db[name].delete_many({})


async def create_users_and_profiles(db):
    now = datetime.utcnow()
    users = []

    admin_id = str(uuid.uuid4())
    users.append(
        {
            "_id": admin_id,
            "email": "admin@itms.com",
            "full_name": "Aditi Rao",
            "role": "admin",
            "password_hash": hashed(UNIVERSAL_PASSWORD),
            "is_active": True,
            "created_at": now,
            "updated_at": now,
        }
    )

    lead_ids = []
    lead_profiles = [
        ("Rohit", "Mehta"),
        ("Neha", "Iyer"),
        ("Karan", "Singh"),
        ("Pooja", "Nair"),
        ("Vikram", "Reddy"),
    ]
    for idx, (name, surname) in enumerate(lead_profiles, start=1):
        lead_id = str(uuid.uuid4())
        lead_ids.append(lead_id)
        users.append(
            {
                "_id": lead_id,
                "email": f"lead{idx}@itms.com",
                "full_name": f"{name} {surname}",
                "role": "team_lead",
                "password_hash": hashed(UNIVERSAL_PASSWORD),
                "is_active": True,
                "created_at": now,
                "updated_at": now,
            }
        )

    interns = []
    intern_user_ids = []
    for idx in range(18):
        first = FIRST_NAMES[idx % len(FIRST_NAMES)]
        last = LAST_NAMES[idx % len(LAST_NAMES)]
        user_id = str(uuid.uuid4())
        intern_user_ids.append(user_id)
        users.append(
            {
                "_id": user_id,
                "email": f"{first.lower()}.{last.lower()}{idx + 1}@itms.com",
                "full_name": f"{first} {last}",
                "role": "intern",
                "password_hash": hashed(UNIVERSAL_PASSWORD),
                "is_active": True,
                "created_at": now,
                "updated_at": now,
            }
        )

        profile_skills = make_skills()
        profile_status = "verified" if idx < 14 else "submitted"
        intern_status = "available"
        interns.append(
            {
                "_id": str(uuid.uuid4()),
                "user_id": user_id,
                "bio": "Motivated intern focused on practical engineering outcomes.",
                "skills": profile_skills,
                "availability": {"days_per_week": 5, "hours_per_day": 6, "timezone": "Asia/Kolkata"},
                "status": intern_status,
                "team_id": None,
                "profile_status": profile_status,
                "domain": random.choice(["Backend", "Frontend", "Data Science", "DevOps", "Cloud"]),
                "experience_level": random.choice(["fresher", "junior"]),
                "interests": random.sample(["open source", "distributed systems", "ml ops", "ui ux", "cloud native"], 2),
                "created_at": now,
                "updated_at": now,
            }
        )

    await db.users.insert_many(users)
    await db.interns.insert_many(interns)
    return admin_id, lead_ids, interns


async def create_teams(db, lead_ids):
    now = datetime.utcnow()
    team_docs = []
    for index, team in enumerate(TEAMS):
        team_docs.append(
            {
                "_id": str(uuid.uuid4()),
                "name": team["name"],
                "description": f"{team['domain']} team focused on delivery and mentoring interns.",
                "domain": team["domain"],
                "required_skills": [
                    {"name": skill, "min_proficiency": "intermediate", "priority": idx + 1}
                    for idx, skill in enumerate(team["required_skills"])
                ],
                "max_capacity": 6,
                # One lead per team in seeded data
                "team_lead_id": lead_ids[index % len(lead_ids)],
                "member_ids": [],
                "status": "active",
                "created_at": now,
                "updated_at": now,
            }
        )
    await db.teams.insert_many(team_docs)
    return team_docs


async def create_memberships(db, admin_id, interns, teams):
    now = datetime.utcnow()
    memberships = []

    # Place first 10 interns; first 3 are in two teams to demonstrate multi-team.
    for idx, intern in enumerate(interns[:10]):
        primary_team = teams[idx % len(teams)]
        memberships.append(
            {
                "membership_id": str(uuid.uuid4()),
                "team_id": primary_team["_id"],
                "intern_id": intern["user_id"],
                "assigned_by": admin_id,
                "type": "manual",
                "active": True,
                "assigned_at": now - timedelta(days=random.randint(1, 40)),
                "created_at": now,
            }
        )
        await db.interns.update_one(
            {"_id": intern["_id"]},
            {"$set": {"status": "assigned", "team_id": primary_team["_id"], "updated_at": now}},
        )
        await db.teams.update_one({"_id": primary_team["_id"]}, {"$addToSet": {"member_ids": intern["_id"]}})

        if idx < 3:
            extra_team = teams[(idx + 1) % len(teams)]
            memberships.append(
                {
                    "membership_id": str(uuid.uuid4()),
                    "team_id": extra_team["_id"],
                    "intern_id": intern["user_id"],
                    "assigned_by": admin_id,
                    "type": "ai",
                    "active": True,
                    "assigned_at": now - timedelta(days=random.randint(1, 20)),
                    "created_at": now,
                }
            )
            await db.teams.update_one({"_id": extra_team["_id"]}, {"$addToSet": {"member_ids": intern["_id"]}})

    if memberships:
        await db.memberships.insert_many(memberships)


async def create_skill_history(db, interns):
    records = []
    now = datetime.utcnow()
    for intern in interns[:12]:
        for skill in intern["skills"][:3]:
            records.append(
                {
                    "snapshot_id": str(uuid.uuid4()),
                    "user_id": intern["user_id"],
                    "skill_name": skill["name"],
                    "level": skill["proficiency"],
                    "recorded_at": now - timedelta(days=60),
                    "source": "manual",
                }
            )
            upgraded = "intermediate" if skill["proficiency"] == "beginner" else skill["proficiency"]
            records.append(
                {
                    "snapshot_id": str(uuid.uuid4()),
                    "user_id": intern["user_id"],
                    "skill_name": skill["name"],
                    "level": upgraded,
                    "recorded_at": now - timedelta(days=5),
                    "source": "resume",
                }
            )
    if records:
        await db.skill_history.insert_many(records)


async def create_recommendations_and_jobs(db, interns):
    now = datetime.utcnow()
    await db.agent_jobs.insert_many(
        [
            {
                "job_id": str(uuid.uuid4()),
                "type": "batch_match",
                "status": "completed",
                "triggered_by": "scheduler",
                "created_at": now - timedelta(days=2),
                "completed_at": now - timedelta(days=2, minutes=-3),
                "result": {"processed": 8, "matched": 6, "no_match": 2, "errors": 0},
            },
            {
                "job_id": str(uuid.uuid4()),
                "type": "skill_scan",
                "status": "completed",
                "triggered_by": "scheduler",
                "created_at": now - timedelta(days=1),
                "completed_at": now - timedelta(days=1, minutes=-2),
                "result": {"teams_scanned": 5, "teams_with_gaps": 2},
            },
        ]
    )

    await db.recommendations.insert_many(
        [
            {
                "rec_id": str(uuid.uuid4()),
                "intern_id": interns[13]["user_id"],
                "candidate_teams": [],
                "ranked_teams": [],
                "summary": "Requires profile completion before accurate matching.",
                "status": "pending",
                "requested_by": "system-batch",
                "created_at": now - timedelta(days=1),
            },
            {
                "rec_id": str(uuid.uuid4()),
                "intern_id": interns[14]["user_id"],
                "candidate_teams": [],
                "ranked_teams": [],
                "summary": "Strong backend fit with moderate frontend potential.",
                "status": "accepted",
                "requested_by": "lead-review",
                "created_at": now - timedelta(days=3),
            },
        ]
    )


async def create_match_proposals(db, teams, interns, lead_ids):
    now = datetime.utcnow()
    if len(teams) < 2 or len(interns) < 2:
        return

    await db.match_proposals.insert_many(
        [
            {
                "proposal_id": str(uuid.uuid4()),
                "team_id": teams[0]["_id"],
                "team_name": teams[0]["name"],
                "intern_profile_id": interns[10]["_id"],
                "intern_user_id": interns[10]["user_id"],
                "source": "team_suggested",
                "match_score": 82.5,
                "match_reason": "matches 2/3 required skills, +1 from resume parse",
                "lead_approved": True,
                "intern_approved": False,
                "status": "pending_intern",
                "auto_queue": True,
                "created_by": lead_ids[0],
                "created_at": now - timedelta(hours=6),
                "updated_at": now - timedelta(hours=6),
            },
            {
                "proposal_id": str(uuid.uuid4()),
                "team_id": teams[1]["_id"],
                "team_name": teams[1]["name"],
                "intern_profile_id": interns[11]["_id"],
                "intern_user_id": interns[11]["user_id"],
                "source": "intern_request",
                "match_score": 74.0,
                "match_reason": "matches 2/3 required skills",
                "lead_approved": False,
                "intern_approved": False,
                "status": "pending_lead",
                "auto_queue": False,
                "created_by": interns[11]["user_id"],
                "created_at": now - timedelta(hours=3),
                "updated_at": now - timedelta(hours=3),
            },
        ]
    )


async def seed():
    random.seed(42)
    await connect_to_mongo()
    db = get_db()
    if db is None:
        raise RuntimeError("MongoDB connection not available")

    await reset_collections(db)
    admin_id, lead_ids, interns = await create_users_and_profiles(db)
    teams = await create_teams(db, lead_ids)
    await create_memberships(db, admin_id, interns, teams)
    await create_skill_history(db, interns)
    await create_recommendations_and_jobs(db, interns)
    await create_match_proposals(db, teams, interns, lead_ids)
    await close_mongo_connection()

    print("Seeding complete.")
    print(f"Universal password for all users: {UNIVERSAL_PASSWORD}")
    print("Admin: admin@itms.com")
    print("Team leads: lead1@itms.com, lead2@itms.com, lead3@itms.com, lead4@itms.com, lead5@itms.com")
    print("Interns: 18 generated with Indian-style names")


if __name__ == "__main__":
    asyncio.run(seed())
