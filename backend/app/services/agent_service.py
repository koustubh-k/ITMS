from typing import Any, Dict, List, Optional

from groq import AsyncGroq

from app.config import settings
from app.database import get_db
from app.models import Role


class AgentService:
    def __init__(self):
        self.client = AsyncGroq(api_key=settings.GROQ_API_KEY)
        self.model = settings.GROQ_MODEL

    def _get_system_prompt(self, role: Role) -> str:
        prompts = {
            Role.INTERN: (
                "You are an AI mentor for interns. "
                "Use only the provided user's personal profile and history context. "
                "Give practical advice about profile quality, matching, skill growth, and onboarding."
            ),
            Role.TEAM_LEAD: (
                "You are an AI assistant for team leads. "
                "Use only the provided lead and team context. "
                "Focus on candidate review, team capacity, skill gaps, and match decisions."
            ),
            Role.ADMIN: (
                "You are an AI operations assistant for admins. "
                "Use only the provided admin/system context. "
                "Focus on actionable operations, bottlenecks, and priority tasks."
            ),
        }
        return prompts.get(role, prompts[Role.INTERN])

    @staticmethod
    def _limit_history(history: Optional[List[Dict[str, Any]]], max_items: int = 12) -> List[Dict[str, str]]:
        if not history:
            return []
        trimmed = history[-max_items:]
        result: List[Dict[str, str]] = []
        for item in trimmed:
            role = item.get("role")
            content = str(item.get("content", "")).strip()
            if role in {"user", "assistant"} and content:
                result.append({"role": role, "content": content[:1200]})
        return result

    async def chat(
        self,
        user_id: str,
        message: str,
        role: Role,
        context: Optional[Dict[str, Any]] = None,
        chat_history: Optional[List[Dict[str, Any]]] = None,
    ) -> str:
        context_info = await self._build_context(user_id, role, context)
        system_prompt = self._get_system_prompt(role)

        messages: List[Dict[str, str]] = [
            {"role": "system", "content": system_prompt},
            {"role": "system", "content": f"User context: {context_info}"},
        ]
        messages.extend(self._limit_history(chat_history))
        messages.append({"role": "user", "content": message})

        try:
            response = await self.client.chat.completions.create(
                model=self.model,
                messages=messages,
                temperature=0.5,
                max_tokens=500,
            )
            return response.choices[0].message.content
        except Exception as exc:
            return f"I hit an error while generating a response: {exc}"

    async def _build_context(
        self,
        user_id: str,
        role: Role,
        extra_context: Optional[Dict[str, Any]] = None,
    ) -> str:
        db = get_db()
        context_parts: List[str] = []

        user = await db.users.find_one({"_id": user_id}, {"full_name": 1, "email": 1, "role": 1})
        if user:
            context_parts.append(f"user_name={user.get('full_name', '')}")
            context_parts.append(f"user_role={user.get('role', '')}")

        if role == Role.INTERN:
            intern = await db.interns.find_one({"user_id": user_id})
            if intern:
                skills = [s.get("name") for s in intern.get("skills", []) if s.get("name")]
                context_parts.append(f"intern_status={intern.get('status', 'unknown')}")
                context_parts.append(f"profile_status={intern.get('profile_status', 'unknown')}")
                context_parts.append(f"domain={intern.get('domain', '')}")
                context_parts.append(f"experience_level={intern.get('experience_level', '')}")
                context_parts.append(f"skills={', '.join(skills) if skills else 'none'}")
                interests = intern.get("interests", [])
                if interests:
                    context_parts.append(f"interests={', '.join(interests)}")

                memberships = await db.memberships.find(
                    {"intern_id": user_id, "active": True},
                    {"team_id": 1, "_id": 0},
                ).to_list(10)
                if memberships:
                    team_ids = [m.get("team_id") for m in memberships if m.get("team_id")]
                    teams = await db.teams.find(
                        {"_id": {"$in": team_ids}},
                        {"name": 1, "_id": 1},
                    ).to_list(10)
                    if teams:
                        context_parts.append(f"active_teams={', '.join(t.get('name', '') for t in teams)}")

        elif role == Role.TEAM_LEAD:
            teams = await db.teams.find({"team_lead_id": user_id}).to_list(20)
            if teams:
                team_summaries = []
                for team in teams:
                    team_id = str(team.get("_id"))
                    current = await db.memberships.count_documents({"team_id": team_id, "active": True})
                    required = [s.get("name") for s in team.get("required_skills", []) if s.get("name")]
                    team_summaries.append(
                        f"{team.get('name')}({current}/{team.get('max_capacity', 0)} required:{'/'.join(required[:4])})"
                    )
                context_parts.append(f"teams_led={'; '.join(team_summaries)}")

        elif role == Role.ADMIN:
            total_interns = await db.interns.count_documents({})
            total_teams = await db.teams.count_documents({})
            available_interns = await db.interns.count_documents({"status": "available"})
            pending_recs = await db.match_proposals.count_documents({"status": {"$in": ["pending_lead", "pending_intern"]}})
            context_parts.append(f"total_interns={total_interns}")
            context_parts.append(f"total_teams={total_teams}")
            context_parts.append(f"available_interns={available_interns}")
            context_parts.append(f"pending_proposals={pending_recs}")

        if extra_context:
            # Include only compact scalar context fields and memory map values.
            compact: Dict[str, str] = {}
            for key, value in extra_context.items():
                if key == "memory" and isinstance(value, dict):
                    for memory_key, memory_value in value.items():
                        compact[f"memory_{memory_key}"] = str(memory_value)[:160]
                    continue
                if isinstance(value, (str, int, float, bool)):
                    compact[key] = str(value)[:160]
            if compact:
                context_parts.append(f"extra={compact}")

        return " | ".join(part for part in context_parts if part).strip() or "No personal context available"


agent_service = AgentService()

