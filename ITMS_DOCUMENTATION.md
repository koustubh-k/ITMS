# ITMS — Agentic Intern & Team Management System

## Complete Implementation Documentation

---

Use this universal password for every seeded account: `password@123`

**Admin**

- `admin@itms.com`

**Team Leads**

- `lead1@itms.com`
- `lead2@itms.com`
- `lead3@itms.com`
- `lead4@itms.com`
- `lead5@itms.com`

**Interns**

1. `aarav.sharma1@itms.com`
2. `aadhya.patel2@itms.com`
3. `vihaan.singh3@itms.com`
4. `ananya.gupta4@itms.com`
5. `ishaan.mehta5@itms.com`
6. `diya.reddy6@itms.com`
7. `arjun.iyer7@itms.com`
8. `kavya.nair8@itms.com`
9. `reyansh.khanna9@itms.com`
10. `myra.bose10@itms.com`
11. `kabir.sharma11@itms.com`
12. `priya.patel12@itms.com`
13. `rohan.singh13@itms.com`
14. `sneha.gupta14@itms.com`
15. `neel.mehta15@itms.com`
16. `tara.reddy16@itms.com`
17. `yash.iyer17@itms.com`
18. `ira.nair18@itms.com`

## Latest Updates (2026-02-23)

- Matching reject flow fixed in UI and backend workflow handling (lead reject works correctly on active pending proposals).
- Agent is now personalized by role + user context and uses per-user persisted chat history.
- Added agent history endpoints and frontend controls (load history, stream toggle, clear chat).
- Admin dashboard is now distinct from team lead dashboard, with dedicated admin analytics blocks.
- Added expandable job details in Agent Jobs page (`/agent-jobs/{job_id}`) for clearer auditability.
- Added full role-based Settings page (`/settings`) for intern profile updates, lead team updates, and admin team CRUD/member management.
- Added backend profile-management support endpoints: `PUT /api/v1/auth/me`, `GET /api/v1/auth/users` (admin).
- Resume upload now triggers pending proposal score recalculation for that intern.

## Table of Contents

1. [Latest Updates](#latest-updates-2026-02-23)
2. [System Overview](#system-overview)
3. [Architecture](#architecture)
4. [Tech Stack](#tech-stack)
5. [Database Schema](#database-schema)
6. [API Endpoints](#api-endpoints)
7. [Authentication Flow](#authentication-flow)
8. [User Roles & Permissions](#user-roles--permissions)
9. [Core Features](#core-features)
10. [AI Integration](#ai-integration)
11. [Frontend Components](#frontend-components)
12. [Data Flow Diagrams](#data-flow-diagrams)
13. [Security](#security)
14. [Deployment](#deployment)
15. [Future Enhancements](#future-enhancements)

---

## System Overview

ITMS is a fully agentic Intern & Team Management System that leverages AI to assist every user type:

- **Interns**: Build profiles, get matched with teams, receive onboarding guidance
- **Team Leads**: Review candidates, get AI-powered recommendations, manage teams
- **Admins**: Monitor system health, manage users, spot optimization opportunities

### Key Features

| Feature                 | Description                                          |
| ----------------------- | ---------------------------------------------------- |
| **RBAC**                | Role-based access control (Intern, Team Lead, Admin) |
| **Profile Management**  | Interns manage skills, availability, bio, status     |
| **Team Management**     | Create teams, set capacity, define required skills   |
| **AI Matching**         | Groq-powered skill-based matching suggestions        |
| **Agentic AI**          | Context-aware chat assistant per role                |
| **Agent History**       | Per-user persisted chat history + optional SSE chat  |
| **Proactive Insights**  | AI flags under-skilled teams, idle interns           |
| **Smart Onboarding**    | AI-guided step-by-step onboarding                    |
| **Streaming Responses** | Real-time AI responses via SSE                       |
| **Notifications**       | In-app alerts for matching, team updates             |
| **Role Settings**       | Role-specific settings and management surface         |
| **Audit Logging**       | Track all sensitive operations                       |

---

## Architecture

### System Architecture Diagram

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                              FRONTEND (React)                               │
│  ┌──────────┐  ┌──────────┐  ┌──────────┐  ┌──────────┐  ┌──────────┐    │
│  │ Dashboard│  │ Matching │  │ Profile  │  │   Chat   │  │ Analytics│    │
│  └────┬─────┘  └────┬─────┘  └────┬─────┘  └────┬─────┘  └────┬─────┘    │
│       └──────────────┴──────────────┴──────────────┴──────────────┘         │
│                                    │                                        │
│                           ┌───────┴───────┐                               │
│                           │   API Client  │                               │
│                           │    (Axios)     │                               │
│                           └───────┬───────┘                               │
└────────────────────────────────────┼───────────────────────────────────────┘
                                     │
                              ┌──────┴──────┐
                              │  CORS Proxy │
                              │  (Vite)     │
                              └──────┬──────┘
                                     │
┌────────────────────────────────────┼───────────────────────────────────────┐
│                                    │         BACKEND (FastAPI)             │
│                           ┌───────┴───────┐                               │
│                           │  API Router   │                               │
│                           │  (FastAPI)    │                               │
│                           └───────┬───────┘                               │
│       ┌───────────────────────────┼───────────────────────────┐            │
│       │                           │                           │            │
│  ┌────┴────┐              ┌──────┴──────┐            ┌──────┴──────┐   │
│  │  Auth   │              │   Services   │            │   Services   │   │
│  │ Router  │              │   (Auth)     │            │   (Matching) │   │
│  └────┬────┘              └──────┬───────┘            └──────┬───────┘   │
│       │                           │                           │            │
│  ┌────┴────┐              ┌──────┴──────┐            ┌──────┴──────┐   │
│  │ Interns │              │   Services  │            │   Services  │   │
│  │ Router  │              │   (Agent)    │            │   (Audit)    │   │
│  └────┬────┘              └──────┬───────┘            └──────────────┘   │
│       │                           │                                          │
│  ┌────┴────┐              ┌──────┴──────┐                                  │
│  │  Teams  │              │   Services   │                                  │
│  │ Router  │              │   (Groq AI)   │                                  │
│  └────┬────┘              └──────────────┘                                  │
│       │                                                                         │
│  ┌────┴──────────────────────────────────────────────────────────────────┐   │
│  │                         DATABASE (MongoDB Atlas)                      │   │
│  │  ┌──────────┐  ┌──────────┐  ┌──────────┐  ┌──────────┐  ┌────────┐  │   │
│  │  │  Users   │  │ Interns  │  │  Teams   │  │ Notifs   │  │ Audit  │  │   │
│  │  └──────────┘  └──────────┘  └──────────┘  └──────────┘  └────────┘  │   │
│  └───────────────────────────────────────────────────────────────────────┘   │
└─────────────────────────────────────────────────────────────────────────────┘
```

### Request-Response Flow

```
┌──────────┐     ┌──────────┐     ┌──────────┐     ┌──────────┐     ┌──────────┐
│  Client  │────▶│  FastAPI │────▶│  Router  │────▶│ Service  │────▶│ Database │
│          │◀────│          │◀────│          │◀────│          │◀────│          │
└──────────┘     └──────────┘     └──────────┘     └──────────┘     └──────────┘
```

---

## Tech Stack

### Backend

| Technology         | Purpose                           |
| ------------------ | --------------------------------- |
| **FastAPI**        | Modern async Python web framework |
| **Motor**          | Async MongoDB driver              |
| **MongoDB Atlas**  | Cloud database                    |
| **Pydantic**       | Data validation                   |
| **python-jose**    | JWT token handling                |
| **passlib/bcrypt** | Password hashing                  |
| **Groq**           | AI/LLM inference                  |
| **uvicorn**        | ASGI server                       |

### Frontend

| Technology        | Purpose              |
| ----------------- | -------------------- |
| **React 18**      | UI framework         |
| **Vite**          | Build tool           |
| **TypeScript**    | Type safety          |
| **Tailwind CSS**  | Styling              |
| **shadcn/ui**     | Component library    |
| **Aceternity UI** | Animation components |
| **Zustand**       | State management     |
| **Axios**         | HTTP client          |

---

## Database Schema

### Users Collection

```
javascript
{
  _id: ObjectId,
  email: String (unique),
  password_hash: String,
  full_name: String,
  role: String (intern|team_lead|admin),
  avatar_url: String (optional),
  is_active: Boolean,
  last_login: DateTime,
  created_at: DateTime,
  updated_at: DateTime
}
```

### Interns Collection

```
javascript
{
  _id: ObjectId,
  user_id: String (ref: Users),
  bio: String (optional),
  skills: [
    {
      name: String,
      proficiency: String (beginner|intermediate|advanced),
      years_experience: Number (optional)
    }
  ],
  availability: {
    days_per_week: Number,
    hours_per_day: Number,
    timezone: String
  },
  status: String (available|assigned|onboarding|inactive),
  team_id: String (optional, ref: Teams),
  performance_rating: Number (optional),
  notes: String (optional),
  created_at: DateTime,
  updated_at: DateTime
}
```

### Teams Collection

```
javascript
{
  _id: ObjectId,
  name: String (unique),
  description: String (optional),
  required_skills: [
    {
      name: String,
      min_proficiency: String,
      priority: Number
    }
  ],
  max_capacity: Number,
  team_lead_id: String (optional, ref: Users),
  member_ids: [String] (ref: Users),
  status: String (active|inactive),
  created_at: DateTime,
  updated_at: DateTime
}
```

### Notifications Collection

```
javascript
{
  _id: ObjectId,
  user_id: String (ref: Users),
  type: String (matching|team_update|system|onboarding),
  title: String,
  message: String,
  read: Boolean,
  created_at: DateTime
}
```

### Audit Logs Collection

```
javascript
{
  _id: ObjectId,
  user_id: String (ref: Users),
  action: String (create|update|delete|login|logout|match),
  resource_type: String,
  resource_id: String,
  details: Object,
  created_at: DateTime
}
```

### Skill History Collection (Phase 2)

```
javascript
{
  _id: ObjectId,
  snapshot_id: String (unique),
  user_id: String (ref: Users),
  skill_name: String,
  level: String (beginner|intermediate|advanced),
  source: String (manual|resume|ai-inferred),
  recorded_at: DateTime
}
```

### Resume Parses Collection (Phase 2)

```
javascript
{
  _id: ObjectId,
  parse_id: String (unique),
  user_id: String (ref: Users),
  raw_text_length: Number,
  extracted_skills: [Object],
  extracted_domain: String,
  confidence: Number,
  summary: String,
  parsed_at: DateTime
}
```

### Match Proposals Collection (Phase 2)

```
javascript
{
  _id: ObjectId,
  proposal_id: String (unique),
  team_id: String (ref: Teams),
  intern_profile_id: String (ref: Interns),
  intern_user_id: String (ref: Users),
  status: String (pending_lead|pending_intern|accepted|lead_rejected|intern_rejected),
  match_score: Number,
  match_reason: String,
  lead_approved: Boolean,
  intern_approved: Boolean,
  source: String (team_suggested|intern_request|auto_approved|auto_queue),
  created_at: DateTime,
  updated_at: DateTime
}
```

### Agent Jobs Collection (Phase 2)

```
javascript
{
  _id: ObjectId,
  job_id: String (unique),
  type: String (batch_match|skill_scan|gap_alert),
  status: String (running|completed|failed),
  triggered_by: String,
  result: Object,
  created_at: DateTime,
  completed_at: DateTime
}
```

### Agent Memory Collection (Phase 2)

```
javascript
{
  _id: ObjectId,
  user_id: String (ref: Users),
  key: String,
  value: Any,
  updated_at: DateTime
}
```

---

## API Endpoints

### Authentication Endpoints

| Method | Endpoint                | Description                    | Access |
| ------ | ----------------------- | ------------------------------ | ------ |
| POST   | `/api/v1/auth/register` | Register new user              | Public |
| POST   | `/api/v1/auth/login`    | Login (sets httpOnly cookies)  | Public |
| POST   | `/api/v1/auth/logout`   | Logout (clears cookies)        | Authenticated |
| POST   | `/api/v1/auth/refresh`  | Refresh access token           | Cookie refresh token |
| GET    | `/api/v1/auth/me`       | Get current user               | Authenticated |
| PUT    | `/api/v1/auth/me`       | Update current user basic profile (name/avatar) | Authenticated |
| GET    | `/api/v1/auth/users`    | List users with optional role filter | Admin |

### Intern Endpoints

| Method | Endpoint               | Description | Access |
| ------ | ---------------------- | ----------- | ------ |
| GET    | `/api/v1/interns/`     | List interns (with filters) | Admin, Team Lead (AI-recommended only for their teams) |
| GET    | `/api/v1/interns/me`   | Get own profile | Intern |
| PUT    | `/api/v1/interns/me`   | Update own profile | Intern |
| GET    | `/api/v1/interns/{id}` | Get intern by ID | Admin |
| POST   | `/api/v1/interns/`     | Create intern profile directly | Admin |
| POST   | `/api/v1/interns/questionnaire/generate` | Generate skill questionnaire with web context | Intern |
| POST   | `/api/v1/interns/questionnaire/submit` | Submit answers and update inferred skill level | Intern |

### Team Endpoints

| Method | Endpoint                                 | Description | Access |
| ------ | ---------------------------------------- | ----------- | ------ |
| GET    | `/api/v1/teams/`                         | List all teams | Admin |
| GET    | `/api/v1/teams/my`                       | List own teams | Team Lead, Admin |
| POST   | `/api/v1/teams/`                         | Create team | Admin |
| GET    | `/api/v1/teams/{id}`                     | Get team with members | Admin, Respective Team Lead, Intern if active team member |
| PUT    | `/api/v1/teams/{id}`                     | Update team | Admin, Respective Team Lead |
| DELETE | `/api/v1/teams/{id}`                     | Delete team | Admin |
| POST   | `/api/v1/teams/{id}/members/{intern_id}` | Add member | Admin, Respective Team Lead |
| DELETE | `/api/v1/teams/{id}/members/{intern_id}` | Remove member | Admin, Respective Team Lead |
| GET    | `/api/v1/teams/intern/{intern_id}/teams` | Intern memberships | Admin, Team Lead, Self Intern |

### Matching Endpoints

| Method | Endpoint                                                     | Description | Access |
| ------ | ------------------------------------------------------------ | ----------- | ------ |
| GET    | `/api/v1/matching/team/{team_id}`                            | Get AI proposals for team | Admin, Respective Team Lead |
| POST   | `/api/v1/matching/team/{team_id}/intern/{intern_id}/approve` | Lead/admin approval step | Admin, Respective Team Lead |
| POST   | `/api/v1/matching/team/{team_id}/auto-approve`               | Auto-approve top N | Admin, Respective Team Lead |
| POST   | `/api/v1/matching/proposals/{proposal_id}/lead-reject`       | Reject by lead/admin (supports active pending states; auto-queue can offer next candidate) | Admin, Respective Team Lead |
| GET    | `/api/v1/matching/me/proposals`                              | Intern proposal list | Intern |
| POST   | `/api/v1/matching/proposals/{proposal_id}/intern-approve`    | Intern approval step | Intern (owner only) |
| POST   | `/api/v1/matching/proposals/{proposal_id}/intern-reject`     | Intern reject step | Intern (owner only) |
| GET    | `/api/v1/matching/me/team-suggestions`                       | Team suggestions for intern | Intern |
| POST   | `/api/v1/matching/team/{team_id}/request`                    | Intern requests a team | Intern |
| GET    | `/api/v1/matching/intern/{intern_id}/teams`                  | Get team matches for intern | Admin, Respective Intern |
| GET    | `/api/v1/matching/proposals`                                 | Proposal feed | Admin, Team Lead (own teams), Intern (own proposals) |
| POST   | `/api/v1/matching/recalculate-scores`                        | Recalculate active proposal scores | Admin |

### Agent Endpoints

| Method | Endpoint                    | Description | Access |
| ------ | --------------------------- | ----------- | ------ |
| POST   | `/api/v1/agent/chat`        | Non-streaming AI chat | Intern, Team Lead, Admin |
| GET    | `/api/v1/agent/chat/stream` | Streaming AI chat (SSE) | Intern, Team Lead, Admin |
| GET    | `/api/v1/agent/history`     | Get per-user persisted chat history | Intern, Team Lead, Admin |
| DELETE | `/api/v1/agent/history`     | Clear current user's chat history | Intern, Team Lead, Admin |
| GET    | `/api/v1/agent/insights`    | Get proactive insights | Intern, Team Lead, Admin |
| GET    | `/api/v1/agent/onboarding`  | Get onboarding guide | Intern, Team Lead, Admin |
| GET    | `/api/v1/agent/memory`      | Get stored AI memories | Intern, Team Lead, Admin |
| DELETE | `/api/v1/agent/memory/{key}`| Remove one memory item | Intern, Team Lead, Admin |

### Analytics Endpoints

| Method | Endpoint                          | Description | Access |
| ------ | --------------------------------- | ----------- | ------ |
| GET    | `/api/v1/analytics/dashboard`     | Dashboard stats | Team Lead, Admin |
| GET    | `/api/v1/analytics/workflow`      | AI workflow counters | Team Lead, Admin |
| GET    | `/api/v1/analytics/skills`        | Skill distribution analysis | Team Lead, Admin |
| GET    | `/api/v1/analytics/trends`        | Audit activity trend lines | Team Lead, Admin |
| GET    | `/api/v1/analytics/multi-team-stats` | Multi-team placement stats | Admin |
| GET    | `/api/v1/analytics/overview`      | System overview stats | Admin |
| GET    | `/api/v1/analytics/interns`       | Intern analytics | Admin |
| GET    | `/api/v1/analytics/teams`         | Team analytics | Admin |

### Resume Endpoints

| Method | Endpoint                 | Description | Access |
| ------ | ------------------------ | ----------- | ------ |
| POST   | `/api/v1/resume/upload`  | Parse PDF resume, merge profile, create skill snapshot, recalculate pending match scores | Intern |
| GET    | `/api/v1/resume/history` | Last 10 resume parse records | Intern |

### Skill Progress Endpoints

| Method | Endpoint                               | Description | Access |
| ------ | -------------------------------------- | ----------- | ------ |
| GET    | `/api/v1/skills/progression`           | Current intern skill progression timeline | Intern |
| GET    | `/api/v1/skills/progression/{intern_id}` | Skill progression by intern | Team Lead, Admin |
| POST   | `/api/v1/skills/update`                | Manual skills update + snapshot | Intern |
| POST   | `/api/v1/skills/confirm-inferred`      | Confirm AI inferred skills | Intern |

### Export Endpoints

| Method | Endpoint                         | Description | Access |
| ------ | -------------------------------- | ----------- | ------ |
| GET    | `/api/v1/exports/available-types` | List downloadable export types | Admin |
| GET    | `/api/v1/exports/csv`           | Download CSV by type | Admin |

### Agent Jobs Endpoints

| Method | Endpoint                         | Description | Access |
| ------ | -------------------------------- | ----------- | ------ |
| POST   | `/api/v1/agent-jobs/batch-match` | Trigger autonomous batch matching | Admin |
| POST   | `/api/v1/agent-jobs/skill-scan`  | Trigger team skill gap scan | Admin |
| GET    | `/api/v1/agent-jobs/`           | List recent autonomous jobs | Admin |
| GET    | `/api/v1/agent-jobs/{job_id}`   | Get a single job details | Admin |

### Notifications Endpoints

| Method | Endpoint                          | Description | Access |
| ------ | --------------------------------- | ----------- | ------ |
| GET    | `/api/v1/notifications/`          | Get active user notifications | Intern, Team Lead, Admin |
| GET    | `/api/v1/notifications/unread-count` | Unread active count | Intern, Team Lead, Admin |
| PUT    | `/api/v1/notifications/{id}/read` | Mark one as read | Intern, Team Lead, Admin |
| POST   | `/api/v1/notifications/{id}/read` | Legacy mark-as-read compatibility endpoint | Intern, Team Lead, Admin |
| POST   | `/api/v1/notifications/read-all`  | Mark all active notifications as read | Intern, Team Lead, Admin |
| DELETE | `/api/v1/notifications/{id}`      | Dismiss one read notification | Intern, Team Lead, Admin |
| DELETE | `/api/v1/notifications/`          | Clear all notifications | Intern, Team Lead, Admin |

Notes:

- Notifications are considered active for 10 minutes from `created_at`.
- Expired notifications are excluded at query time and removed by TTL index.

### Frontend Route Access

| Frontend Route | Purpose | Access |
| -------------- | ------- | ------ |
| `/dashboard` | Role-based summary and insights | Intern, Team Lead, Admin |
| `/agent` | AI assistant subpage (chat + insights + onboarding + memory) | Intern, Team Lead, Admin |
| `/matching` | Two-way approval matching workflow | Intern, Team Lead, Admin |
| `/notifications` | Notification inbox (toggle unread/all, mark read, dismiss read) | Intern, Team Lead, Admin |
| `/resume` | Resume upload and parse | Intern |
| `/skills` | Skill progression timeline | Intern |
| `/settings` | Role-based settings (profile/team/admin management) | Intern, Team Lead, Admin |
| `/agent-jobs` | Autonomous jobs control center | Admin |

---

## Authentication Flow

### Login Flow

```
┌──────────┐                           ┌──────────┐                           ┌──────────┐
│  Client  │                           │  FastAPI │                           │ MongoDB  │
└────┬─────┘                           └────┬─────┘                           └────┬─────┘
     │                                      │                                     │
     │  1. POST /auth/login                │                                     │
     │  {email, password}                  │                                     │
     │────────────────────────────────────▶│                                     │
     │                                      │                                     │
     │                                      │  2. Find user by email            │
     │                                      │────────────────────────────────────▶│
     │                                      │                                     │
     │                                      │  3. Verify password (bcrypt)       │
     │                                      │◀────────────────────────────────────│
     │                                      │                                     │
     │                                      │  4. Generate JWT tokens           │
     │                                      │                                     │
     │                                      │  5. Set httpOnly cookies           │
     │                                      │◀────────────────────────────────────│
     │                                      │                                     │
     │  200 OK {tokens in cookies}         │                                     │
     │◀────────────────────────────────────│                                     │
     │                                      │                                     │
```

### Token Refresh Flow

```
┌──────────┐                           ┌──────────┐                           ┌──────────┐
│  Client  │                           │  FastAPI │                           │ MongoDB  │
└────┬─────┘                           └────┬─────┘                           └────┬─────┘
     │                                      │                                     │
     │  1. POST /auth/refresh               │                                     │
     │  (with refresh_token cookie)         │                                     │
     │────────────────────────────────────▶│                                     │
     │                                      │                                     │
     │                                      │  2. Decode refresh token          │
     │                                      │                                     │
     │                                      │  3. Verify token                  │
     │                                      │                                     │
     │                                      │  4. Generate new tokens           │
     │                                      │                                     │
     │                                      │  5. Set new cookies               │
     │                                      │◀────────────────────────────────────│
     │                                      │                                     │
     │  200 OK {new tokens}                 │                                     │
     │◀────────────────────────────────────│                                     │
     │                                      │                                     │
```

---

## User Roles & Permissions

### Role Hierarchy

```
┌─────────────────────────────────────────────────┐
│                    ADMIN                        │
│  • Full system access                          │
│  • Create/delete teams                         │
│  • View all analytics                          │
│  • Manage users                                │
│  • Approve matches                             │
└─────────────────────┬───────────────────────────┘
                      │
          ┌───────────┴───────────┐
          │                       │
          ▼                       ▼
┌─────────────────────┐   ┌─────────────────────┐
│    TEAM LEAD        │   │       INTERN        │
│  • Manage own team  │   │  • Manage profile  │
│  • Add/remove mems  │   │  • View teams      │
│  • Use AI matching  │   │  • Request to join  │
│  • View team stats  │   │  • Chat with AI     │
└─────────────────────┘   └─────────────────────┘
```

### Permission Matrix

| Feature | Admin | Team Lead | Intern |
| ------- | ----- | --------- | ------ |
| Create Team | Yes | No | No |
| Delete Team | Yes | No | No |
| Update Team | Yes | Yes (own team) | No |
| Add/Remove Team Member | Yes | Yes (own team) | No |
| View Teams | All teams | Own teams only | Only teams where intern is a member |
| List Interns | All interns | AI-recommended interns for own teams | No |
| Approve Team-Initiated Match | Yes | Yes (own team) | No |
| Approve/Reject Proposal as Intern | No | No | Yes (own proposals only) |
| View Analytics | All analytics | Dashboard/workflow/skills/trends | No |
| Trigger Agent Jobs | Yes | No | No |
| Manage Own Account Profile (`/auth/me`) | Yes | Yes | Yes |
| Manage Intern Profile (`/interns/me`) | No | No | Yes |
| Manage Team Settings (own/all by role) | Yes (all teams) | Yes (own teams) | No |
| Resume Upload | No | No | Yes |
| Skill Progress | Yes (by intern) | Yes (by intern) | Yes (self) |
| Chat with AI Agent | Yes | Yes | Yes |
| Notifications Center | Yes | Yes | Yes |

---

## Core Features

### 1. User Authentication

- **Register**: Create account with email, password, name, role
- **Login**: Email/password with httpOnly JWT cookies
- **Token Refresh**: Automatic token renewal
- **Logout**: Clear all tokens

### 2. Intern Profile Management

```
┌────────────────────────────────────────────────────────────┐
│                  Intern Profile Lifecycle                   │
├────────────────────────────────────────────────────────────┤
│                                                            │
│   ┌──────────┐    ┌──────────┐    ┌──────────┐          │
│   │ REGISTER │───▶│ COMPLETE │───▶│ GET      │          │
│   │ Profile  │    │ Profile  │    │ MATCHED  │          │
│   └──────────┘    └──────────┘    └──────────┘          │
│                         │                │               │
│                         ▼                ▼               │
│                  ┌──────────────┐   ┌──────────┐        │
│                  │   AVAILABLE  │   │ASSIGNED  │        │
│                  │   (search)   │   │ (working)│        │
│                  └──────────────┘   └──────────┘        │
│                                                │         │
│                                                ▼         │
│                                         ┌──────────┐    │
│                                         │ ONBOARD  │    │
│                                         │ (active) │    │
│                                         └──────────┘    │
│                                                            │
└────────────────────────────────────────────────────────────┘
```

### 3. Team Management

- Create teams with name, description, capacity
- Define required skills with priorities
- Assign team lead
- Add/remove members
- Track current capacity

### 4. AI-Assisted Matching

```
┌─────────────────────────────────────────────────────────────┐
│                     Matching Flow                            │
├─────────────────────────────────────────────────────────────┤
│                                                              │
│  Team Lead/Admin                                            │
│       │                                                      │
│       ▼                                                      │
│  ┌─────────────────┐                                        │
│  │ Select Team     │                                        │
│  └────────┬────────┘                                        │
│           │                                                  │
│           ▼                                                  │
│  ┌─────────────────┐    ┌─────────────────┐               │
│  │ Request AI      │───▶│ Groq AI         │               │
│  │ Matches         │    │ Analyzes        │               │
│  └────────┬────────┘    │ Skills &       │               │
│           │              │ Requirements    │               │
│           │              └────────┬────────┘               │
│           │                       │                        │
│           ▼                       ▼                        │
│  ┌─────────────────────────────────────────────┐           │
│  │ Return Ranked Intern Suggestions            │           │
│  │ • Score (0-100)                             │           │
│  │ • Match Reason                              │           │
│  │ • Skill Overlap                             │           │
│  └─────────────────────────────────────────────┘           │
│           │                                                  │
│           ▼                                                  │
│  ┌─────────────────┐                                        │
│  │ Human Approval  │                                        │
│  │ (Team Lead/     │                                        │
│  │  Admin)         │                                        │
│  └────────┬────────┘                                        │
│           │                                                  │
│           ▼                                                  │
│  ┌─────────────────┐                                        │
│  │ Execute Match   │                                        │
│  │ • Add to team   │                                        │
│  │ • Update status │                                        │
│  │ • Notify intern │                                        │
│  │ • Log audit    │                                        │
│  └─────────────────┘                                        │
│                                                              │
└─────────────────────────────────────────────────────────────┘
```

### 5. Agentic AI Assistant

The AI assistant adapts behavior based on the logged-in user's role and personal context, and keeps per-user persisted chat history.

#### Intern Role

- Profile completion guidance
- Skill development suggestions
- Team exploration tips
- Onboarding assistance

#### Team Lead Role

- Team performance insights
- Skill gap analysis
- Candidate recommendations
- Capacity management tips

#### Admin Role

- System health monitoring
- Utilization analytics
- User management guidance
- Optimization suggestions

#### Agent History + Memory

- Each user has isolated chat history persisted in `agent_chats` (`/api/v1/agent/history`).
- Chat history can be cleared per user (`DELETE /api/v1/agent/history`).
- Lightweight key-value memory is stored separately in `agent_memory` (`/api/v1/agent/memory`).

### 6. Role-Specific Dashboards + Settings

- **Admin dashboard**: uses `/analytics/overview`, `/analytics/interns`, `/analytics/teams`, workflow counters, and expandable agent-job details.
- **Team lead dashboard**: focuses on own teams, own proposal queue, team capacity, and lead-scoped insights.
- **Intern dashboard**: focuses on profile readiness, questionnaire-driven skill growth, and personal insights.
- **Settings page (`/settings`)**:
  - Intern: own profile + skills + availability
  - Team lead: own team updates + member management
  - Admin: full team CRUD, team lead assignment, and intern inspector tools

---

## AI Integration

### Groq API Integration

```
┌──────────────┐      ┌──────────────┐      ┌──────────────┐
│   FastAPI    │      │  Groq SDK    │      │  Groq API    │
│   Router     │─────▶│  (async)     │─────▶│  (cloud)     │
└──────────────┘      └──────────────┘      └──────────────┘
                             │
                             ▼
                      ┌──────────────┐
                      │   Parser     │
                      │   Response   │
                      └──────────────┘
```

### Streaming Chat

```
Client ──GET /agent/chat/stream?message=...──▶ Server
                                                  │
                                                  ▼
                                            ┌──────────┐
                                            │  SSE    │
                                            │ Stream  │
                                            └────┬─────┘
                                                 │
         ┌───────────────────────────────────────┼───────────────┐
         │               Server-Sent Events      │               │
         ▼                                       ▼               ▼
   {"event":"message","data":"..."}    {"event":"message","data":"..."}  {"event":"done"}
```

### Proactive Insights

The system automatically generates insights based on:

| Trigger             | Insight Type             |
| ------------------- | ------------------------ |
| Incomplete profile  | Profile completion       |
| Available intern    | Team matching suggestion |
| Team under capacity | Recruitment reminder     |
| Skill gaps detected | Training recommendations |
| Low utilization     | Optimization tips        |

---

## Frontend Components

### Current Routes (React Router)

| Route | Page | Access |
| ----- | ---- | ------ |
| /login | LoginPage.tsx | Public |
| /register | RegisterPage.tsx | Public |
| /dashboard | DashboardPage.tsx | Intern, Team Lead, Admin |
| /agent | AgentPage.tsx | Intern, Team Lead, Admin |
| /matching | MatchingPage.tsx | Intern, Team Lead, Admin |
| /notifications | NotificationsPage.tsx | Intern, Team Lead, Admin |
| /resume | ResumeUploadPage.tsx | Intern |
| /skills | SkillProgressPage.tsx | Intern |
| /settings | SettingsPage.tsx | Intern, Team Lead, Admin |
| /agent-jobs | AgentJobsPage.tsx | Admin |

### Shared Components

| Component | Purpose |
| --------- | ------- |
| Layout.tsx | Top nav, role-aware sidebar, notification badge |
| GlowCard.tsx | Elevated card shell for dashboard and workflows |
| TimelineCard.tsx | Skill progression timeline visualization |
| AIWorkflowVisualizer.tsx | Visual summary of AI matching pipeline |
| AgentMemoryPanel.tsx | View/remove stored memory keys from AI context |
| SkillQuestionnairePanel.tsx | Dynamic skill-assessment questionnaire UI |

### Zustand Stores

| Store | Responsibility |
| ----- | -------------- |
| authStore.ts | Session bootstrap, login/logout/register, current user |
| dashboardStore.ts | Role-specific dashboard state (intern/lead/admin) + analytics aggregation |
| matchingStore.ts | Team/intern matching state, proposals, approvals |
| agentStore.ts | Agent chat history, per-user message state, streaming toggle, onboarding/insights |
| agentJobsStore.ts | Admin autonomous job trigger/status state |

### Frontend Notes

- Team leads use /teams/my in stores to avoid unauthorized access to admin-only /teams/.
- Notifications page supports unread toggle, mark read, dismiss read notifications, and clear all.
- Notification badge refreshes on timer and on explicit page actions via the notifications:updated event.
- Settings page wires role-specific flows:
  - Intern: `/auth/me`, `/interns/me`, `/matching/intern/{intern_id}/teams`, `/teams/intern/{intern_id}/teams`
  - Team lead: `/teams/my`, `/teams/{id}`, team member add/remove routes
  - Admin: full team CRUD + intern inspector + suggested team checks
- Agent page loads persisted chat history on entry and supports both normal chat and SSE stream mode.

---

## Data Flow Diagrams

### User Registration Flow

```
[Register Page]
      │
      ▼
┌─────────────────┐
│ Validate Input  │
│ (Pydantic)     │
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│ Check Existing │
│ User           │
└────────┬────────┘
         │
    ┌────┴────┐
    │ Exists? │
    └────┬────┘
     No  │  Yes
    ┌────┴────┐
    ▼         ▼
┌───────┐  ┌──────────────┐
│ Hash  │  │ Error: Email │
│Passwd │  │ Already Exist │
└───┬───┘  └──────────────┘
    │
    ▼
┌─────────────────┐
│ Create User     │
│ (MongoDB)       │
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│ If Intern:      │
│ Create Profile  │
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│ Return User     │
│ Response        │
└─────────────────┘
```

### Profile Update Flow

```
[Profile Page]
      │
      ▼
┌─────────────────┐
│ User Edits      │
│ Profile         │
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│ PUT /interns/me │
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│ Auth Check      │
│ (JWT Token)     │
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│ Validate Input  │
│ (Pydantic)     │
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│ Update MongoDB  │
│ Interns Collect │
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│ Log Audit       │
│ (Action:Update) │
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│ Return Updated  │
│ Profile         │
└─────────────────┘
```

---

## Security

### Security Features Implemented

| Feature               | Implementation                    |
| --------------------- | --------------------------------- |
| **XSS Protection**    | httpOnly cookies for JWT storage  |
| **CSRF Protection**   | SameSite=lax on cookies           |
| **Password Hashing**  | bcrypt with salt                  |
| **JWT Expiry**        | 30-minute access tokens           |
| **Token Rotation**    | 7-day refresh tokens              |
| **Password Limit Guard** | Password length capped to 72 bytes before bcrypt |
| **Role-Based Access** | Server-side RBAC on all endpoints |
| **Input Validation**  | Pydantic models                   |
| **CORS**              | Restricted to frontend origin     |
| **Audit Logging**     | All sensitive operations tracked  |
| **Notification Expiry** | MongoDB TTL index + active-window filtering (10 minutes) |

### Cookie Security

```
python
response.set_cookie(
    key="access_token",
    value=access_token,
    httponly=True,      # JavaScript cannot access
    samesite="lax",    # CSRF protection
    secure=False,       # True in production (HTTPS)
    max_age=30 * 60    # 30 minutes
)
```

### PII Safety in AI Prompts

AI prompt context is scoped to the current authenticated user:

- Intern: own profile, own skills, own memberships
- Team lead: own teams, team capacity, team requirements
- Admin: system-level aggregate metrics
- Memory/history are isolated by `user_id`; no cross-user chat history is mixed

---

## Getting Started

### Quick Start

This section explains how to set up and run the ITMS application locally.

#### 1. Backend Setup

```bash
cd itms/backend
python -m venv venv
venv\Scripts\python.exe -m pip install -r requirements.txt
```

#### 2. Configure Backend Environment

Create `backend/.env` with at least:

```env
MONGO_URL=mongodb://localhost:27017/itms
SECRET_KEY=change-this-in-production
GROQ_API_KEY=gsk_your_key_here
FRONTEND_URL=http://localhost:5173
APP_ENV=development
DEBUG=true
```

Notes:

- Keep `MONGO_URL` in standard URI format (for example `mongodb://localhost:27017/itms`), not path-only values.
- Backend also accepts DB name from URI and falls back safely if omitted.

#### 3. Seed Test Data

```bash
cd itms/backend
venv\Scripts\python.exe seed.py
```

Seeded login password for all users: `password@123`.

#### 4. Run Backend

```bash
cd itms/backend
venv\Scripts\python.exe -m uvicorn app.main:app --reload --port 8000
```

Backend URL: `http://127.0.0.1:8000`

#### 5. Frontend Setup + Run

```bash
cd itms/frontend
npm install
npm run dev
```

Frontend URL: `http://localhost:5173`

#### 6. Optional Smoke Test

With backend running and seeded data loaded:

```bash
cd itms/backend
venv\Scripts\python.exe smoke_test_phase2.py --base-url http://127.0.0.1:8000
```

### Virtual Environment Management

#### Windows

```
bash
# Create virtual environment
python -m venv venv

# Activate
venv\Scripts\activate

# Deactivate
deactivate
```

#### Linux/Mac

```
bash
# Create virtual environment
python3 -m venv venv

# Activate
source venv/bin/activate

# Deactivate
deactivate
```

### Verify Installation

After starting the backend, verify it's running:

```
bash
# Health check
curl http://127.0.0.1:8000/health

# Expected output: {"status":"healthy"}

# Root endpoint
curl http://127.0.0.1:8000/

# Expected output: {"message":"ITMS API","version":"1.0.0","docs":"/docs"}
```

### Access Points

| Service            | URL                         |
| ------------------ | --------------------------- |
| Backend API        | http://127.0.0.1:8000       |
| API Docs (Swagger) | http://127.0.0.1:8000/docs  |
| API Docs (ReDoc)   | http://127.0.0.1:8000/redoc |
| Frontend           | http://localhost:5173       |

---

## Deployment

### Prerequisites

1. **MongoDB Atlas**
   - Create free M0 cluster
   - Add database user
   - Whitelist IP: 0.0.0.0/0 (dev)
   - Get connection string

2. **Groq API**
   - Sign up at console.groq.com
   - Create API key
   - Default model: llama-3.3-70b-versatile

### Environment Variables

#### Backend (.env)

```
env
MONGO_URL=mongodb+srv://...
SECRET_KEY=your-secure-secret-key
GROQ_API_KEY=gsk_...
FRONTEND_URL=http://localhost:5173
APP_ENV=development
```

#### Frontend (.env)

```
env
VITE_API_URL=http://localhost:8000
```

### Running the Application

```
bash
# Backend
cd backend
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000

# Frontend
cd frontend
npm install
npm run dev
```

### Production Checklist

- [ ] Set `SECRET_KEY` to strong random string
- [ ] Enable HTTPS (secure=True on cookies)
- [ ] Update CORS to production domain
- [ ] Configure MongoDB Atlas VPC peering
- [ ] Set up reverse proxy (nginx)
- [ ] Enable monitoring/logging
- [ ] Configure environment variables

---

## Future Enhancements

### Phase 3 (Backlog Ideas)

| Feature                 | Description                   |
| ----------------------- | ----------------------------- |
| Email Notifications     | SMTP integration              |
| OAuth2/OIDC             | Social login (Google, GitHub) |
| Object Storage          | S3 for file uploads           |
| Real-time Notifications | WebSocket push notifications  |
| Calendar Integration    | Scheduling availability       |
| Bulk User Ops           | Admin bulk invite/disable workflows |
| SLA Monitors            | Alerting for stale approvals and queue latency |

### Potential Improvements

- Advanced AI matching with ML models
- Performance analytics per intern
- Team collaboration features
- Mobile app (React Native)
- Slack/Teams integration
- Custom onboarding workflows

---

## API Documentation

Interactive API documentation available at:

- **Swagger UI**: http://localhost:8000/docs
- **ReDoc**: http://localhost:8000/redoc

---

## Support & Resources

| Resource      | Link                         |
| ------------- | ---------------------------- |
| FastAPI Docs  | https://fastapi.tiangolo.com |
| MongoDB Atlas | https://cloud.mongodb.com    |
| Groq Console  | https://console.groq.com     |
| React         | https://react.dev            |
| Tailwind CSS  | https://tailwindcss.com      |

---

## License

MIT License - See LICENSE file for details

---

_Last Updated: 2026-02-23_
_Version: 2.0.0_
