from motor.motor_asyncio import AsyncIOMotorClient, AsyncIOMotorDatabase
from app.config import settings
import logging
from pymongo.uri_parser import parse_uri

logger = logging.getLogger(__name__)

client: AsyncIOMotorClient = None
db: AsyncIOMotorDatabase = None


async def connect_to_mongo():
    """Connect to MongoDB using motor async driver."""
    global client, db
    try:
        mongo_url = (settings.MONGO_URL or "").strip().strip('"').strip("'")
        if not mongo_url:
            raise ValueError("MONGO_URL is empty")

        db_name = "itms"
        try:
            parsed = parse_uri(mongo_url)
            if parsed.get("database"):
                db_name = parsed["database"]
            elif getattr(settings, "DATABASE_NAME", None):
                db_name = settings.DATABASE_NAME
        except Exception:
            if getattr(settings, "DATABASE_NAME", None):
                db_name = settings.DATABASE_NAME

        client = AsyncIOMotorClient(mongo_url)
        db = client.get_database(db_name)

        # Test connection
        await client.admin.command('ping')
        logger.info(f"Connected to MongoDB successfully (db={db_name})")
        
        # Create indexes
        await create_indexes()
    except Exception as e:
        logger.error(f"Failed to connect to MongoDB: {e}")
        logger.warning("Continuing without database connection")


async def create_indexes():
    """Create necessary indexes for the database."""
    async def _create_index(collection, keys, **kwargs):
        try:
            await collection.create_index(keys, **kwargs)
        except Exception as e:
            logger.warning(
                f"Skipping index on {collection.name} for keys={keys} kwargs={kwargs}: {e}"
            )

    # Users collection
    await _create_index(db.users, "email", unique=True)
    await _create_index(db.users, "role")

    # Interns collection
    await _create_index(db.interns, "user_id", unique=True)
    await _create_index(db.interns, "status")
    await _create_index(db.interns, "skills.name")
    await _create_index(db.interns, "profile_status")

    # Teams collection
    await _create_index(db.teams, "name", unique=True)
    await _create_index(db.teams, "team_lead_id")
    await _create_index(db.teams, "required_skills.name")

    # Memberships (multi-team support)
    await _create_index(db.memberships, "membership_id", unique=True)
    await _create_index(db.memberships, [("intern_id", 1), ("active", 1)])
    await _create_index(db.memberships, [("team_id", 1), ("active", 1)])
    await _create_index(db.memberships, "assigned_at")

    # Notifications collection
    await _create_index(db.notifications, "user_id")
    await _create_index(db.notifications, [("user_id", 1), ("read", 1)])
    try:
        # Replace legacy non-TTL index on created_at (if present) with TTL index.
        existing_indexes = await db.notifications.index_information()
        for index_name, index_data in existing_indexes.items():
            if index_name == "_id_":
                continue
            key_spec = index_data.get("key", [])
            if key_spec == [("created_at", 1)] and index_name != "notifications_created_at_ttl":
                await db.notifications.drop_index(index_name)
        await db.notifications.create_index(
            "created_at",
            name="notifications_created_at_ttl",
            expireAfterSeconds=600,
        )
    except Exception as e:
        logger.warning(f"Skipping TTL index on notifications.created_at: {e}")

    # Audit logs collection
    await _create_index(db.audit_logs, "actor")
    await _create_index(db.audit_logs, "user_id")
    await _create_index(db.audit_logs, "action")
    await _create_index(db.audit_logs, "created_at")

    # Skill history collection (Phase 2)
    await _create_index(db.skill_history, [("user_id", 1), ("recorded_at", -1)])
    await _create_index(db.skill_history, [("user_id", 1), ("skill_name", 1)])

    # Agent jobs collection (Phase 2)
    await _create_index(db.agent_jobs, "job_id", unique=True)
    await _create_index(db.agent_jobs, [("type", 1), ("status", 1)])
    await _create_index(db.agent_jobs, "created_at")

    # Agent memory collection (Phase 2)
    await _create_index(db.agent_memory, [("user_id", 1), ("key", 1)], unique=True)

    # Agent chat history (Phase 2)
    await _create_index(db.agent_chats, "chat_id", unique=True)
    await _create_index(db.agent_chats, [("user_id", 1), ("created_at", -1)])

    # Resume parses collection (Phase 2)
    await _create_index(db.resume_parses, [("user_id", 1), ("parsed_at", -1)])
    await _create_index(db.resume_parses, "parse_id", unique=True)

    # CSV exports
    await _create_index(db.csv_exports, "export_id", unique=True)
    await _create_index(db.csv_exports, [("requested_by", 1), ("created_at", -1)])

    # Recommendations collection (Phase 2)
    await _create_index(db.recommendations, "rec_id", unique=True, sparse=True)
    await _create_index(db.recommendations, "intern_id")
    await _create_index(db.recommendations, "status")

    # Match proposals (mutual approval workflow)
    await _create_index(db.match_proposals, "proposal_id", unique=True)
    await _create_index(db.match_proposals, [("team_id", 1), ("status", 1)])
    await _create_index(db.match_proposals, [("intern_user_id", 1), ("status", 1)])
    await _create_index(db.match_proposals, "updated_at")

    # Skill questionnaire sessions
    await _create_index(db.skill_questionnaires, "questionnaire_id", unique=True)
    await _create_index(db.skill_questionnaires, [("user_id", 1), ("status", 1)])
    await _create_index(db.skill_questionnaires, "created_at")

    logger.info("Database indexes ensured")


async def close_mongo_connection():
    """Close MongoDB connection."""
    global client
    if client:
        client.close()
        logger.info("MongoDB connection closed")


def get_db() -> AsyncIOMotorDatabase:
    """Get the database instance."""
    return db
