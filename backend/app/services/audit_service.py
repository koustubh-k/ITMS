from datetime import datetime
from typing import Optional
import uuid

from app.database import get_db
from app.models import AuditAction


async def log_audit(
    user_id: str,
    action: AuditAction,
    resource_type: str,
    resource_id: Optional[str] = None,
    details: Optional[dict] = None,
):
    """Legacy audit logger kept for existing routes."""
    db = get_db()
    await db.audit_logs.insert_one(
        {
            "event_id": str(uuid.uuid4()),
            "user_id": user_id,
            "action": action.value,
            "resource_type": resource_type,
            "resource_id": resource_id,
            "details": details or {},
            "created_at": datetime.utcnow(),
        }
    )


async def log_event(
    db,
    actor: str,
    action: str,
    target_type: str,
    target_id: Optional[str] = None,
    payload: Optional[dict] = None,
):
    """Phase 2 event logger for autonomous workflows."""
    await db.audit_logs.insert_one(
        {
            "event_id": str(uuid.uuid4()),
            "actor": actor,
            "action": action,
            "target_type": target_type,
            "target_id": target_id,
            "payload": payload or {},
            "created_at": datetime.utcnow(),
        }
    )
