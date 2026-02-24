from datetime import datetime
from typing import Any


async def remember(db, user_id: str, key: str, value: Any):
    """Store a memory for a user — persists across sessions"""
    await db.agent_memory.update_one(
        {"user_id": user_id, "key": key},
        {"$set": {"value": value, "updated_at": datetime.utcnow()}},
        upsert=True
    )


async def recall(db, user_id: str, key: str, default=None) -> Any:
    record = await db.agent_memory.find_one({"user_id": user_id, "key": key})
    return record.get("value") if record else default


async def recall_all(db, user_id: str) -> dict:
    records = await db.agent_memory.find({"user_id": user_id}).to_list(100)
    return {r.get("key", ""): r.get("value") for r in records if r.get("key")}


async def forget(db, user_id: str, key: str):
    await db.agent_memory.delete_one({"user_id": user_id, "key": key})
