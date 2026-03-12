# ITMS — Agentic Intern & Team Management System

## Complete Implementation Documentation

## Table of Contents

1. [System Overview](#system-overview)
2. [Architecture](#architecture)
3. [Tech Stack](#tech-stack)
4. [Database Schema](#database-schema)
5. [API Endpoints](#api-endpoints)
6. [Authentication Flow](#authentication-flow)
7. [User Roles & Permissions](#user-roles--permissions)
8. [Core Features](#core-features)
9. [AI Integration](#ai-integration)
10. [Frontend Components](#frontend-components)
11. [Data Flow Diagrams](#data-flow-diagrams)
12. [Security](#security)
13. [Deployment](#deployment)
14. [Future Enhancements](#future-enhancements)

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
| **Proactive Insights**  | AI flags under-skilled teams, idle interns           |
| **Smart Onboarding**    | AI-guided step-by-step onboarding                    |
| **Streaming Responses** | Real-time AI responses via SSE                       |
| **Notifications**       | In-app alerts for matching, team updates             |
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

---

## API Endpoints

### Authentication Endpoints

| Method | Endpoint                | Description                   |
| ------ | ----------------------- | ----------------------------- |
| POST   | `/api/v1/auth/register` | Register new user             |
| POST   | `/api/v1/auth/login`    | Login (sets httpOnly cookies) |
| POST   | `/api/v1/auth/logout`   | Logout (clears cookies)       |
| POST   | `/api/v1/auth/refresh`  | Refresh access token          |
| GET    | `/api/v1/auth/me`       | Get current user              |

### Intern Endpoints

| Method | Endpoint               | Description                 |
| ------ | ---------------------- | --------------------------- | ---------------------------------------- |
| GET    | `/api/v1/interns/`     | List interns (with filters) | -admin,-AI recommended only for leads    |
| GET    | `/api/v1/interns/me`   | Get own profile             | -all interns                             |
| PUT    | `/api/v1/interns/me`   | Update own profile          | -all interns(settings page or something) |
| GET    | `/api/v1/interns/{id}` | Get intern by ID            | -admin -selects to view                  |

### Team Endpoints

| Method | Endpoint                                 | Description           |
| ------ | ---------------------------------------- | --------------------- | ---------------------------------------------------------------- |
| GET    | `/api/v1/teams/`                         | List teams            | admin only                                                       |
| POST   | `/api/v1/teams/`                         | Create team (admin)   | admin only                                                       |
| GET    | `/api/v1/teams/{id}`                     | Get team with members | to admin and the respective team lead and intern if part of team |
| PUT    | `/api/v1/teams/{id}`                     | Update team           | admin,respective team lead                                       |
| POST   | `/api/v1/teams/{id}/members/{intern_id}` | Add member            | admin,respective team lead                                       |
| DELETE | `/api/v1/teams/{id}/members/{intern_id}` | Remove member         | admin,respective team lead                                       |

### Matching Endpoints

| Method | Endpoint                                                     | Description                 |
| ------ | ------------------------------------------------------------ | --------------------------- | -------------------------- |
| GET    | `/api/v1/matching/team/{team_id}`                            | Get AI matches for team     | admin,respective team lead |
| POST   | `/api/v1/matching/team/{team_id}/intern/{intern_id}/approve` | Approve match               | admin,respective team lead |
| GET    | `/api/v1/matching/intern/{intern_id}/teams`                  | Get team matches for intern | admin, respective interns, |

### Agent Endpoints

make a subpage or something
| Method | Endpoint | Description |
| ------ | --------------------------- | ----------------------- |
| POST | `/api/v1/agent/chat` | Non-streaming AI chat | all user
| GET | `/api/v1/agent/chat/stream` | Streaming AI chat (SSE) | all user
| GET | `/api/v1/agent/insights` | Get proactive insights | all user
| GET | `/api/v1/agent/onboarding` | Get onboarding guide | all user

### Analytics Endpoints

| Method | Endpoint                     | Description           |
| ------ | ---------------------------- | --------------------- | ----- |
| GET    | `/api/v1/analytics/overview` | System overview stats | admin |
| GET    | `/api/v1/analytics/interns`  | Intern analytics      | admin |
| GET    | `/api/v1/analytics/teams`    | Team analytics        | admin |

### Notifications Endpoints

to all respectively , make a toogled sidebar view to view notific, can dismiss read notific, expire in 10 mins
| Method | Endpoint | Description |
| ------ | --------------------------------- | ----------------------- |
| GET | `/api/v1/notifications/` | Get user notifications |
| PUT | `/api/v1/notifications/{id}/read` | Mark as read |
| DELETE | `/api/v1/notifications/` | Clear all notifications |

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

| Feature            | Admin | Team Lead     | Intern |
| ------------------ | ----- | ------------- | ------ |
| Create Team        | ✅    | ❌            | ❌     |
| Delete Team        | ✅    | ❌            | ❌     |
| Add Team Member    | ✅    | ✅ (own team) | ❌     |
| Remove Team Member | ✅    | ✅ (own team) | ❌     |
| View All Teams     | ✅    | ✅            | ✅     |
| Use AI Matching    | ✅    | ✅            | ❌     |
| Approve Match      | ✅    | ✅            | ❌     |
| View Analytics     | ✅    | ✅ (own team) | ❌     |
| Manage Profile     | ✅    | ✅            | ✅     |
| Chat with AI       | ✅    | ✅            | ✅     |
| View Notifications | ✅    | ✅            | ✅     |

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

The AI assistant adapts its behavior based on the user's role:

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

### Page Structure

```
┌─────────────────────────────────────────────────────────┐
│                     App.tsx                              │
│  ┌─────────────────────────────────────────────────────┐│
│  │               React Router                          ││
│  │  ┌─────────┐ ┌─────────┐ ┌─────────┐ ┌─────────┐ ││
│  │  │/        │ │/login   │ │/register│ │/dashboard│ ││
│  │  └─────────┘ └─────────┘ └─────────┘ └─────────┘ ││
│  │  ┌─────────┐ ┌─────────┐ ┌─────────────────────┐ ││
│  │  │/teams   │ │/teams/: │ │/matching/team/:id   │ ││
│  │  │         │ │id       │ │                     │ ││
│  │  └─────────┘ └─────────┘ └─────────────────────┘ ││
│  └─────────────────────────────────────────────────────┘│
└─────────────────────────────────────────────────────────┘
```

### Key Components

| Component               | Description                           |
| ----------------------- | ------------------------------------- |
| `Layout.tsx`            | Main layout with sidebar, header      |
| `DashboardPage.tsx`     | Role-specific dashboard with insights |
| `MatchingPage.tsx`      | AI-powered matching interface         |
| `AIChat.tsx`            | Streaming chat component              |
| `ProactiveInsights.tsx` | AI-generated suggestions              |
| `LoginPage.tsx`         | Login form                            |
| `RegisterPage.tsx`      | Registration form                     |

### State Management (Zustand)

```
typescript
// Auth Store Structure
interface AuthState {
  user: User | null;
  token: string | null;
  isAuthenticated: boolean;

  // Actions
  login: (credentials) => Promise<void>;
  logout: () => Promise<void>;
  register: (userData) => Promise<void>;
  refreshToken: () => Promise<void>;
  checkAuth: () => Promise<void>;
}
```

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
| **Role-Based Access** | Server-side RBAC on all endpoints |
| **Input Validation**  | Pydantic models                   |
| **CORS**              | Restricted to frontend origin     |
| **Audit Logging**     | All sensitive operations tracked  |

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

AI prompts only include:

- Skills (not names)
- Team requirements (not personal info)
- Domain knowledge (not PII)

---

## Getting Started

### Quick Start

This section explains how to set up and run the ITMS application locally.

#### 1. Clone and Setup

```
bash
# Navigate to project directory
cd itms

# Backend setup
cd backend

# Create virtual environment
python -m venv venv

# Activate virtual environment (Windows)
venv\Scripts\python.exe -m pip install -r requirements.txt

# Activate virtual environment (Linux/Mac)
source venv/bin/activate
pip install -r requirements.txt
```

#### 2. Configure Environment Variables

Create a `.env` file in the `backend/` directory:

```
env
# MongoDB
MONGO_URL=mongodb://localhost:27017/itms

# JWT Secrets
SECRET_KEY=your-super-secret-key-change-in-production

# Groq AI (get from console.groq.com)
GROQ_API_KEY=gsk_your-groq-api-key-here

# CORS
FRONTEND_URL=http://localhost:5173

# App
APP_ENV=development
DEBUG=true
```

#### 3. Run the Backend

```
bash
# With virtual environment activated
uvicorn app.main:app --reload --port 8000
```

The backend will be available at: http://127.0.0.1:8000

#### 4. Run the Frontend

```
bash
# Navigate to frontend directory
cd ../frontend

# Install dependencies
npm install

# Start development server
npm run dev
```

The frontend will be available at: http://localhost:5173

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

### Phase 2 (Planned)

| Feature                 | Description                   |
| ----------------------- | ----------------------------- |
| Resume Uploads          | PDF resume storage            |
| Email Notifications     | SMTP integration              |
| OAuth2/OIDC             | Social login (Google, GitHub) |
| Object Storage          | S3 for file uploads           |
| Export to CSV           | Data export functionality     |
| Real-time Notifications | WebSocket push notifications  |
| Calendar Integration    | Scheduling availability       |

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

Use this universal password for every seeded account: `password@123`

**Admin**

- `admin@itms.com`

**Team Leads**

- `lead1@itms.com`
- `lead2@itms.com`
- `lead3@itms.com`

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

---

_Last Updated: 2024_
_Version: 1.0.0_
