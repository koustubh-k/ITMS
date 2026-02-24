import asyncio
import json
from datetime import datetime
import uuid
from typing import Any, Dict, List

from fastapi import APIRouter, BackgroundTasks, Depends
from groq import AsyncGroq
from sse_starlette.sse import EventSourceResponse

from app.config import settings
from app.database import get_db
from app.models import Role
from app.services.agent_memory import forget, recall_all, remember
from app.services.agent_service import agent_service
from app.services.auth_service import get_current_user

router = APIRouter(prefix="/agent", tags=["agent"])


def _serialize_history(records: List[dict]) -> List[dict]:
    output: List[Dict[str, Any]] = []
    for record in records:
        output.append(
            {
                "chat_id": record.get("chat_id"),
                "role": record.get("role"),
                "content": record.get("content", ""),
                "created_at": record.get("created_at").isoformat() if record.get("created_at") else None,
            }
        )
    return output


async def _get_chat_history(db, user_id: str, limit: int = 40) -> List[dict]:
    records = (
        await db.agent_chats.find({"user_id": user_id}, {"_id": 0})
        .sort("created_at", -1)
        .limit(limit)
        .to_list(limit)
    )
    return list(reversed(records))


async def _store_chat_message(db, user_id: str, role: str, content: str, source: str = "chat"):
    text = (content or "").strip()
    if not text:
        return
    await db.agent_chats.insert_one(
        {
            "chat_id": str(uuid.uuid4()),
            "user_id": user_id,
            "role": role,
            "content": text,
            "source": source,
            "created_at": datetime.utcnow(),
        }
    )


async def _extract_and_save_memories(db, user_id: str, user_message: str):
    prompt = f"""Extract key facts worth remembering about this user from their message.
Message: "{user_message}"

Return ONLY JSON:
{{"memories":[{{"key":"short_key","value":"fact to remember"}}]}}
Only include clear factual preferences. Max 2 memories."""

    try:
        client = AsyncGroq(api_key=settings.GROQ_API_KEY)
        response = await client.chat.completions.create(
            model="llama-3.1-8b-instant",
            messages=[{"role": "user", "content": prompt}],
            temperature=0.1,
            max_tokens=200,
        )
        content = response.choices[0].message.content.replace("```json", "").replace("```", "").strip()
        result = json.loads(content)
        for memory in result.get("memories", []):
            key = (memory.get("key") or "").strip()
            value = memory.get("value")
            if key and value is not None:
                await remember(db, user_id, key, value)
    except Exception:
        return


@router.post("/chat")
async def chat(
    data: dict,
    background_tasks: BackgroundTasks,
    current_user=Depends(get_current_user),
    db=Depends(get_db),
):
    message = (data.get("message") or "").strip()
    context = data.get("context") or {}
    if not message:
        return {"response": "Please provide a message."}

    user_id = str(current_user.id)
    memory = await recall_all(db, user_id)
    if memory:
        context["memory"] = memory

    history = await _get_chat_history(db, user_id, limit=24)
    response = await agent_service.chat(
        user_id=user_id,
        message=message,
        role=current_user.role,
        context=context,
        chat_history=history,
    )

    await _store_chat_message(db, user_id, "user", message)
    await _store_chat_message(db, user_id, "assistant", response)

    messages = data.get("messages", [])
    latest_user_message = message
    if messages and isinstance(messages[-1], dict):
        latest_user_message = messages[-1].get("content", message)
    background_tasks.add_task(_extract_and_save_memories, db, user_id, latest_user_message)
    return {"response": response}


@router.get("/chat/stream")
async def chat_stream(
    message: str,
    current_user=Depends(get_current_user),
    db=Depends(get_db),
):
    user_id = str(current_user.id)
    user_message = message.strip()

    async def event_generator():
        if not user_message:
            yield {"event": "error", "data": json.dumps({"error": "Message is required"})}
            return

        client = AsyncGroq(api_key=settings.GROQ_API_KEY)
        history = await _get_chat_history(db, user_id, limit=24)
        context_info = await agent_service._build_context(user_id, current_user.role)
        memory = await recall_all(db, user_id)
        if memory:
            context_info = f"{context_info} | memory={memory}"
        system_prompt = agent_service._get_system_prompt(current_user.role)

        prompt_messages = [
            {"role": "system", "content": system_prompt},
            {"role": "system", "content": f"User context: {context_info}"},
        ]
        prompt_messages.extend(
            [
                {"role": record.get("role"), "content": record.get("content", "")}
                for record in history
                if record.get("role") in {"user", "assistant"} and record.get("content")
            ]
        )
        prompt_messages.append({"role": "user", "content": user_message})

        assistant_chunks: List[str] = []
        try:
            stream = await client.chat.completions.create(
                model=settings.GROQ_MODEL,
                messages=prompt_messages[-30:],
                temperature=0.5,
                max_tokens=500,
                stream=True,
            )
            async for chunk in stream:
                delta = chunk.choices[0].delta.content if chunk.choices else None
                if delta:
                    assistant_chunks.append(delta)
                    yield {"event": "message", "data": json.dumps({"content": delta})}
                    await asyncio.sleep(0.01)

            assistant_message = "".join(assistant_chunks).strip()
            await _store_chat_message(db, user_id, "user", user_message, source="stream")
            await _store_chat_message(db, user_id, "assistant", assistant_message, source="stream")
            await _extract_and_save_memories(db, user_id, user_message)
            yield {"event": "done", "data": json.dumps({"done": True})}
        except Exception as exc:
            yield {"event": "error", "data": json.dumps({"error": str(exc)})}
        finally:
            await client.close()

    return EventSourceResponse(event_generator())


@router.get("/history")
async def get_chat_history(
    limit: int = 100,
    current_user=Depends(get_current_user),
    db=Depends(get_db),
):
    bounded = min(max(limit, 1), 300)
    history = await _get_chat_history(db, str(current_user.id), limit=bounded)
    return {"messages": _serialize_history(history), "count": len(history)}


@router.delete("/history")
async def clear_chat_history(current_user=Depends(get_current_user), db=Depends(get_db)):
    result = await db.agent_chats.delete_many({"user_id": str(current_user.id)})
    return {"message": "Chat history cleared", "deleted_count": result.deleted_count}


@router.get("/insights")
async def get_proactive_insights(current_user=Depends(get_current_user), db=Depends(get_db)):
    insights = []

    if current_user.role == Role.INTERN:
        intern = await db.interns.find_one({"user_id": str(current_user.id)})
        if intern:
            missing = []
            if not intern.get("skills"):
                missing.append("Add your technical skills")
            if not intern.get("bio"):
                missing.append("Write a short bio")
            if not intern.get("availability"):
                missing.append("Set your availability")
            if missing:
                insights.append(
                    {
                        "type": "profile",
                        "priority": "high",
                        "message": "Complete your profile: " + ", ".join(missing),
                    }
                )
            if intern.get("status") == "available":
                insights.append(
                    {
                        "type": "matching",
                        "priority": "medium",
                        "message": "You are currently unassigned; try AI matching for faster placement.",
                    }
                )

    elif current_user.role == Role.TEAM_LEAD:
        team = await db.teams.find_one({"team_lead_id": str(current_user.id)})
        if team:
            team_id = str(team["_id"])
            current = await db.memberships.count_documents({"team_id": team_id, "active": True})
            max_cap = team.get("max_capacity", 10)
            if current < max_cap:
                insights.append(
                    {
                        "type": "capacity",
                        "priority": "high",
                        "message": f"Your team has {max_cap - current} open slots.",
                    }
                )

            required = {s["name"].lower() for s in team.get("required_skills", [])}
            memberships = await db.memberships.find({"team_id": team_id, "active": True}).to_list(200)
            member_skills = set()
            for membership in memberships:
                intern = await db.interns.find_one({"user_id": membership["intern_id"]})
                if intern:
                    member_skills.update([s["name"].lower() for s in intern.get("skills", [])])
            gaps = required - member_skills
            if gaps:
                insights.append(
                    {
                        "type": "skills",
                        "priority": "medium",
                        "message": f"Skill gaps detected: {', '.join(sorted(gaps))}.",
                    }
                )

    elif current_user.role == Role.ADMIN:
        total_interns = await db.interns.count_documents({})
        available_interns = await db.interns.count_documents({"status": "available"})
        total_teams = await db.teams.count_documents({})
        if available_interns > 10:
            insights.append(
                {
                    "type": "utilization",
                    "priority": "high",
                    "message": f"{available_interns} interns are unassigned. Review pending recommendations.",
                }
            )
        insights.append(
            {
                "type": "stats",
                "priority": "low",
                "message": (
                    f"System overview: {total_interns} interns, {total_teams} teams, "
                    f"{available_interns} available"
                ),
            }
        )

    return {"insights": insights}


@router.get("/onboarding")
async def get_onboarding_guide(current_user=Depends(get_current_user)):
    if current_user.role == Role.INTERN:
        guide = [
            {"step": 1, "title": "Complete Your Profile", "description": "Add skills, bio, and availability."},
            {"step": 2, "title": "Browse Teams", "description": "Explore teams aligned with your strengths."},
            {"step": 3, "title": "Request Assignment", "description": "Use AI matching suggestions."},
            {"step": 4, "title": "Start Contributing", "description": "Begin team onboarding and tasks."},
        ]
    elif current_user.role == Role.TEAM_LEAD:
        guide = [
            {"step": 1, "title": "Set Required Skills", "description": "Define skills and priorities for your team."},
            {"step": 2, "title": "Review Matches", "description": "Use AI recommendations to shortlist candidates."},
            {"step": 3, "title": "Assign Interns", "description": "Approve matches and track capacity."},
            {"step": 4, "title": "Monitor Gaps", "description": "Use skill-gap scans and alerts."},
        ]
    else:
        guide = [
            {"step": 1, "title": "Monitor Jobs", "description": "Track autonomous jobs in Agent Jobs."},
            {"step": 2, "title": "Review Recommendations", "description": "Resolve pending AI recommendations."},
            {"step": 3, "title": "Export Reports", "description": "Download CSV exports for analytics."},
            {"step": 4, "title": "Optimize Operations", "description": "Use weekly digest and alerts."},
        ]
    return {"guide": guide}


@router.get("/memory")
async def get_memory(current_user=Depends(get_current_user), db=Depends(get_db)):
    memory = await recall_all(db, str(current_user.id))
    return {"memory": memory}


@router.delete("/memory/{key}")
async def delete_memory(key: str, current_user=Depends(get_current_user), db=Depends(get_db)):
    await forget(db, str(current_user.id), key)
    return {"message": f"Forgot '{key}'"}

