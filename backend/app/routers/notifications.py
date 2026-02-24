from datetime import datetime, timedelta

from fastapi import APIRouter, Depends, HTTPException, status
from pymongo import ReturnDocument
from bson import ObjectId

from app.database import get_db
from app.services.auth_service import get_current_user

router = APIRouter(prefix="/notifications", tags=["notifications"])
NOTIFICATION_EXPIRY_MINUTES = 10


def _active_query(user_id: str) -> dict:
    cutoff = datetime.utcnow() - timedelta(minutes=NOTIFICATION_EXPIRY_MINUTES)
    return {"user_id": user_id, "created_at": {"$gte": cutoff}}


def _notification_selector(notification_id: str) -> dict:
    selectors = [{"notification_id": notification_id}, {"_id": notification_id}]
    if ObjectId.is_valid(notification_id):
        selectors.append({"_id": ObjectId(notification_id)})
    return {"$or": selectors}


@router.get("/")
async def list_notifications(current_user=Depends(get_current_user), db=Depends(get_db)):
    user_id = str(current_user.id)
    cutoff = datetime.utcnow() - timedelta(minutes=NOTIFICATION_EXPIRY_MINUTES)
    # Best-effort cleanup for immediately hiding expired notifications
    await db.notifications.delete_many({"user_id": user_id, "created_at": {"$lt": cutoff}})

    notifications = (
        await db.notifications.find(_active_query(user_id))
        .sort("created_at", -1)
        .limit(50)
        .to_list(length=50)
    )
    return [
        {
            "id": str(n.get("_id", n.get("notification_id", ""))),
            "notification_id": n.get("notification_id"),
            "type": n.get("type"),
            "title": n.get("title"),
            "message": n.get("message"),
            "read": n.get("read", False),
            "created_at": n.get("created_at").isoformat() if n.get("created_at") else None,
            "payload": n.get("payload"),
        }
        for n in notifications
    ]


async def _mark_as_read(notification_id: str, current_user=Depends(get_current_user), db=Depends(get_db)):
    result = await db.notifications.find_one_and_update(
        {**_notification_selector(notification_id), "user_id": str(current_user.id)},
        {"$set": {"read": True}},
        return_document=ReturnDocument.AFTER,
    )
    if not result:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Notification not found")
    return {"message": "Notification marked as read"}


@router.put("/{notification_id}/read")
async def mark_as_read_put(notification_id: str, current_user=Depends(get_current_user), db=Depends(get_db)):
    return await _mark_as_read(notification_id, current_user, db)


@router.post("/{notification_id}/read")
async def mark_as_read_post(notification_id: str, current_user=Depends(get_current_user), db=Depends(get_db)):
    return await _mark_as_read(notification_id, current_user, db)


@router.post("/read-all")
async def mark_all_as_read(current_user=Depends(get_current_user), db=Depends(get_db)):
    await db.notifications.update_many(
        {**_active_query(str(current_user.id)), "read": False},
        {"$set": {"read": True}},
    )
    return {"message": "All notifications marked as read"}


@router.delete("/")
async def clear_all_notifications(current_user=Depends(get_current_user), db=Depends(get_db)):
    result = await db.notifications.delete_many({"user_id": str(current_user.id)})
    return {"message": "Notifications cleared", "deleted_count": result.deleted_count}


@router.delete("/{notification_id}")
async def dismiss_notification(notification_id: str, current_user=Depends(get_current_user), db=Depends(get_db)):
    notification = await db.notifications.find_one(
        {**_notification_selector(notification_id), "user_id": str(current_user.id)},
        {"read": 1},
    )
    if not notification:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Notification not found")
    if not notification.get("read", False):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Only read notifications can be dismissed")

    await db.notifications.delete_one(
        {**_notification_selector(notification_id), "user_id": str(current_user.id)}
    )
    return {"message": "Notification dismissed"}


@router.get("/unread-count")
async def get_unread_count(current_user=Depends(get_current_user), db=Depends(get_db)):
    count = await db.notifications.count_documents({**_active_query(str(current_user.id)), "read": False})
    return {"unread_count": count}
