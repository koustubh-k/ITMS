"""
Phase 2 end-to-end smoke test against a running backend server.

Usage:
  python smoke_test_phase2.py --base-url http://127.0.0.1:8000
"""

from __future__ import annotations

import argparse
import time
import uuid
from typing import Any, Iterable

import httpx
from httpx import ResponseNotRead


def make_pdf_bytes() -> bytes:
    # Build a simple text-based PDF in-memory for resume upload testing.
    import fitz

    doc = fitz.open()
    page = doc.new_page()
    text = (
        "Aarav Sharma\n"
        "Backend Engineer\n"
        "Skills: Python, FastAPI, MongoDB, Docker, SQL\n"
        "Experience: Built APIs and internal tooling for a startup.\n"
    )
    page.insert_text((72, 72), text)
    pdf = doc.tobytes()
    doc.close()
    return pdf


class SmokeTester:
    def __init__(self, base_url: str):
        self.base_url = base_url.rstrip("/")
        self.api = f"{self.base_url}/api/v1"
        self.failures: list[str] = []
        self.passes: list[str] = []

    def _record(self, ok: bool, label: str, detail: str = ""):
        if ok:
            self.passes.append(label)
            print(f"[PASS] {label}")
        else:
            entry = f"{label} :: {detail}" if detail else label
            self.failures.append(entry)
            print(f"[FAIL] {entry}")

    def _expect_status(
        self,
        response: httpx.Response,
        allowed: int | Iterable[int],
        label: str,
    ) -> bool:
        allowed_set = {allowed} if isinstance(allowed, int) else set(allowed)
        ok = response.status_code in allowed_set
        body_preview = ""
        try:
            body_preview = response.text[:300]
        except ResponseNotRead:
            body_preview = "<streaming response>"
        self._record(ok, label, f"status={response.status_code}, body={body_preview}")
        return ok

    def _client(self) -> httpx.Client:
        return httpx.Client(base_url=self.base_url, timeout=45.0, follow_redirects=False)

    def login(self, client: httpx.Client, email: str, password: str, label: str) -> bool:
        response = client.post(
            f"{self.api}/auth/login",
            data={"username": email, "password": password},
        )
        ok = self._expect_status(response, 200, f"{label}: auth/login")
        if not ok:
            return False

        has_access = "access_token" in client.cookies
        has_refresh = "refresh_token" in client.cookies
        self._record(has_access and has_refresh, f"{label}: auth cookies set", str(client.cookies))
        me = client.get(f"{self.api}/auth/me")
        self._expect_status(me, 200, f"{label}: auth/me")
        refresh = client.post(f"{self.api}/auth/refresh")
        self._expect_status(refresh, 200, f"{label}: auth/refresh")
        return True

    def run(self) -> int:
        anon = self._client()
        admin = self._client()
        lead = self._client()
        intern = self._client()

        # Basic health and unauthenticated behavior.
        self._expect_status(anon.get(f"{self.base_url}/health"), 200, "health")
        self._expect_status(anon.get(f"{self.api}/auth/me"), 401, "auth/me unauthorized")
        self._expect_status(anon.post(f"{self.api}/auth/refresh"), 401, "auth/refresh unauthorized")

        if not self.login(admin, "admin@itms.com", "password@123", "admin"):
            return 1
        if not self.login(lead, "lead1@itms.com", "password@123", "lead"):
            return 1
        if not self.login(intern, "aarav.sharma1@itms.com", "password@123", "intern"):
            return 1

        # Interns routes.
        interns_response = admin.get(f"{self.api}/interns/")
        if not self._expect_status(interns_response, 200, "admin: interns/list"):
            return 1
        intern_profiles = interns_response.json()
        if not intern_profiles:
            self._record(False, "seed interns present", "No intern profiles in DB")
            return 1
        sample_profile = intern_profiles[0]
        sample_profile_id = sample_profile["id"]
        sample_user_id = sample_profile["user_id"]

        self._expect_status(intern.get(f"{self.api}/interns/me"), 200, "intern: interns/me")
        self._expect_status(
            intern.put(
                f"{self.api}/interns/me",
                json={
                    "bio": "Backend-focused intern from smoke test",
                    "skills": [{"name": "Python", "proficiency": "advanced"}],
                    "availability": {"days_per_week": 5, "hours_per_day": 6, "timezone": "Asia/Kolkata"},
                    "status": "available",
                },
            ),
            200,
            "intern: interns/update me",
        )
        self._expect_status(admin.get(f"{self.api}/interns/{sample_profile_id}"), 200, "admin: interns/get by id")
        self._expect_status(
            anon.post(
                f"{self.api}/interns/",
                json={
                    "user_id": str(uuid.uuid4()),
                    "bio": "Created via smoke test",
                    "skills": [{"name": "Python", "proficiency": "beginner"}],
                    "availability": {"days_per_week": 3, "hours_per_day": 4, "timezone": "Asia/Kolkata"},
                    "status": "available",
                },
            ),
            200,
            "public: interns/create",
        )

        # Teams routes.
        teams_response = admin.get(f"{self.api}/teams/")
        if not self._expect_status(teams_response, 200, "admin: teams/list"):
            return 1
        teams = teams_response.json()
        if not teams:
            self._record(False, "seed teams present", "No teams in DB")
            return 1
        sample_team_id = teams[0]["id"]

        created_team = admin.post(
            f"{self.api}/teams/",
            json={
                "name": f"Smoke Team {uuid.uuid4().hex[:6]}",
                "description": "Created by smoke test",
                "required_skills": [
                    {"name": "Python", "min_proficiency": "intermediate", "priority": 1},
                    {"name": "FastAPI", "min_proficiency": "intermediate", "priority": 2},
                ],
                "max_capacity": 4,
            },
        )
        if not self._expect_status(created_team, 200, "admin: teams/create"):
            return 1
        created_team_id = created_team.json()["id"]

        self._expect_status(admin.get(f"{self.api}/teams/{created_team_id}"), 200, "admin: teams/get")
        self._expect_status(
            admin.put(
                f"{self.api}/teams/{created_team_id}",
                json={"description": "Updated by smoke test", "max_capacity": 5},
            ),
            200,
            "admin: teams/update",
        )
        self._expect_status(
            admin.post(f"{self.api}/teams/{created_team_id}/members/{sample_profile_id}"),
            200,
            "admin: teams/add member",
        )
        self._expect_status(
            admin.get(f"{self.api}/teams/intern/{sample_user_id}/teams"),
            200,
            "admin: teams/get intern teams",
        )
        self._expect_status(
            admin.delete(f"{self.api}/teams/{created_team_id}/members/{sample_profile_id}"),
            200,
            "admin: teams/remove member",
        )

        # Matching routes.
        self._expect_status(
            admin.get(f"{self.api}/matching/team/{sample_team_id}", params={"limit": 5}),
            200,
            "admin: matching/team",
        )
        self._expect_status(
            lead.get(f"{self.api}/matching/team/{sample_team_id}", params={"limit": 5}),
            200,
            "lead: matching/team",
        )
        self._expect_status(
            admin.get(f"{self.api}/matching/intern/{sample_profile_id}/teams", params={"limit": 5}),
            200,
            "admin: matching/intern teams",
        )

        # Skill progression.
        self._expect_status(
            intern.post(
                f"{self.api}/skills/update",
                json={
                    "skills": [
                        {"name": "Python", "level": "advanced"},
                        {"name": "FastAPI", "level": "intermediate"},
                    ]
                },
            ),
            200,
            "intern: skills/update",
        )
        self._expect_status(intern.get(f"{self.api}/skills/progression"), 200, "intern: skills/progression")
        self._expect_status(
            admin.get(f"{self.api}/skills/progression/{sample_user_id}"),
            200,
            "admin: skills/progression by intern",
        )
        self._expect_status(
            intern.post(f"{self.api}/skills/confirm-inferred", json={"skills": [], "notification_id": None}),
            200,
            "intern: skills/confirm-inferred",
        )

        # Resume routes.
        pdf_bytes = make_pdf_bytes()
        resume_upload = intern.post(
            f"{self.api}/resume/upload",
            files={"file": ("resume.pdf", pdf_bytes, "application/pdf")},
        )
        self._expect_status(resume_upload, 200, "intern: resume/upload")
        self._expect_status(intern.get(f"{self.api}/resume/history"), 200, "intern: resume/history")

        # Agent routes.
        self._expect_status(intern.get(f"{self.api}/agent/insights"), 200, "intern: agent/insights")
        self._expect_status(intern.get(f"{self.api}/agent/onboarding"), 200, "intern: agent/onboarding")
        self._expect_status(intern.get(f"{self.api}/agent/memory"), 200, "intern: agent/memory get")
        self._expect_status(
            intern.post(
                f"{self.api}/agent/chat",
                json={"message": "I prefer backend systems and distributed systems.", "context": {"from": "smoke-test"}},
            ),
            200,
            "intern: agent/chat",
        )
        with intern.stream("GET", f"{self.api}/agent/chat/stream", params={"message": "Hello"}) as stream_response:
            self._expect_status(stream_response, 200, "intern: agent/chat/stream")

        memory_after = intern.get(f"{self.api}/agent/memory")
        self._expect_status(memory_after, 200, "intern: agent/memory get after chat")
        memory_payload = memory_after.json().get("memory", {})
        if memory_payload:
            first_key = next(iter(memory_payload.keys()))
            self._expect_status(
                intern.delete(f"{self.api}/agent/memory/{first_key}"),
                200,
                "intern: agent/memory delete",
            )

        # Notifications routes.
        self._expect_status(admin.get(f"{self.api}/notifications/unread-count"), 200, "admin: notifications/unread")
        notifications = admin.get(f"{self.api}/notifications/")
        if self._expect_status(notifications, 200, "admin: notifications/list"):
            notif_list = notifications.json()
            if notif_list:
                first = notif_list[0]
                notif_id = first.get("notification_id") or first.get("id")
                if notif_id:
                    self._expect_status(
                        admin.post(f"{self.api}/notifications/{notif_id}/read"),
                        200,
                        "admin: notifications/read one",
                    )
        self._expect_status(admin.post(f"{self.api}/notifications/read-all"), 200, "admin: notifications/read all")

        # Analytics routes.
        self._expect_status(admin.get(f"{self.api}/analytics/dashboard"), 200, "admin: analytics/dashboard")
        self._expect_status(admin.get(f"{self.api}/analytics/skills"), 200, "admin: analytics/skills")
        self._expect_status(admin.get(f"{self.api}/analytics/trends", params={"days": 7}), 200, "admin: analytics/trends")
        self._expect_status(admin.get(f"{self.api}/analytics/multi-team-stats"), 200, "admin: analytics/multi-team-stats")

        # Exports routes (used by frontend).
        self._expect_status(admin.get(f"{self.api}/exports/available-types"), 200, "admin: exports/available-types")
        for export_type in ["interns", "teams", "placements", "recommendations", "audit"]:
            self._expect_status(
                admin.get(f"{self.api}/exports/csv", params={"type": export_type}),
                200,
                f"admin: exports/csv ({export_type})",
            )

        # Agent jobs routes.
        jobs_before = admin.get(f"{self.api}/agent-jobs/")
        self._expect_status(jobs_before, 200, "admin: agent-jobs/list before")
        self._expect_status(admin.post(f"{self.api}/agent-jobs/skill-scan"), 200, "admin: agent-jobs/skill-scan")
        self._expect_status(admin.post(f"{self.api}/agent-jobs/batch-match"), 200, "admin: agent-jobs/batch-match")
        time.sleep(2)
        jobs_after = admin.get(f"{self.api}/agent-jobs/")
        if self._expect_status(jobs_after, 200, "admin: agent-jobs/list after"):
            jobs_data = jobs_after.json()
            if jobs_data:
                self._expect_status(
                    admin.get(f"{self.api}/agent-jobs/{jobs_data[0]['job_id']}"),
                    200,
                    "admin: agent-jobs/get by id",
                )

        # Auth logout to complete flow.
        self._expect_status(admin.post(f"{self.api}/auth/logout"), 200, "admin: auth/logout")
        self._expect_status(lead.post(f"{self.api}/auth/logout"), 200, "lead: auth/logout")
        self._expect_status(intern.post(f"{self.api}/auth/logout"), 200, "intern: auth/logout")

        print("\n=== Smoke Summary ===")
        print(f"Passed: {len(self.passes)}")
        print(f"Failed: {len(self.failures)}")
        if self.failures:
            print("Failures:")
            for failure in self.failures:
                print(f"- {failure}")
            return 1
        return 0


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--base-url", default="http://127.0.0.1:8000")
    args = parser.parse_args()
    tester = SmokeTester(args.base_url)
    return tester.run()


if __name__ == "__main__":
    raise SystemExit(main())
