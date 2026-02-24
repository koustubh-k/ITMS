from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager

from app.config import settings
from app.database import connect_to_mongo, close_mongo_connection
from app.routers import auth, interns, teams, matching, agent, analytics, notifications, resume, exports, skill_progress, agent_jobs
from app.services.agent_scheduler import scheduler, start_scheduler


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan events."""
    # Startup
    await connect_to_mongo()
    start_scheduler()
    yield
    # Shutdown
    if scheduler.running:
        scheduler.shutdown(wait=False)
    await close_mongo_connection()


app = FastAPI(
    title=settings.APP_NAME,
    description="Agentic Intern & Team Management System",
    version=settings.APP_VERSION,
    lifespan=lifespan
)

configured_origin = settings.FRONTEND_URL.rstrip("/")
allowed_origins = sorted(
    {
        configured_origin,
        "http://localhost:5173",
        "http://127.0.0.1:5173",
    }
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins,
    allow_origin_regex=r"^https?://(localhost|127\.0\.0\.1)(:\d+)?$",
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers with API prefix
api_prefix = settings.API_PREFIX
app.include_router(auth.router, prefix=api_prefix)
app.include_router(interns.router, prefix=api_prefix)
app.include_router(teams.router, prefix=api_prefix)
app.include_router(matching.router, prefix=api_prefix)
app.include_router(agent.router, prefix=api_prefix)
app.include_router(analytics.router, prefix=api_prefix)
app.include_router(notifications.router, prefix=api_prefix)
app.include_router(resume.router, prefix=api_prefix)
app.include_router(exports.router, prefix=api_prefix)
app.include_router(skill_progress.router, prefix=api_prefix)
app.include_router(agent_jobs.router, prefix=api_prefix)


@app.get("/")
async def root():
    """Root endpoint."""
    return {
        "message": f"{settings.APP_NAME} API",
        "version": settings.APP_VERSION,
        "docs": "/docs"
    }


@app.get("/health")
async def health_check():
    """Health check endpoint."""
    return {"status": "healthy"}
