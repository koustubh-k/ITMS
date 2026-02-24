from fastapi import APIRouter, BackgroundTasks, Depends

from app.database import get_db
from app.services.auth_service import get_current_user, require_role
from app.services.batch_service import run_batch_matching, run_skill_gap_scan
from app.workers.background import enqueue

router = APIRouter(prefix="/agent-jobs", tags=["agent-jobs"])


@router.post("/batch-match")
async def trigger_batch_match(
    background_tasks: BackgroundTasks,
    current_user=Depends(require_role("admin")),
    db=Depends(get_db),
):
    enqueue(background_tasks, run_batch_matching, db, str(current_user.id))
    return {"message": "Batch matching job started. You will be notified when complete."}


@router.post("/skill-scan")
async def trigger_skill_scan(
    background_tasks: BackgroundTasks,
    current_user=Depends(require_role("admin")),
    db=Depends(get_db),
):
    enqueue(background_tasks, run_skill_gap_scan, db, str(current_user.id))
    return {"message": "Skill gap scan started. Team leads will be notified of gaps."}


@router.get("/")
async def list_jobs(current_user=Depends(require_role("admin")), db=Depends(get_db)):
    jobs = await db.agent_jobs.find({}, {"_id": 0}).sort("created_at", -1).limit(50).to_list(50)
    return jobs


@router.get("/{job_id}")
async def get_job(job_id: str, current_user=Depends(require_role("admin")), db=Depends(get_db)):
    job = await db.agent_jobs.find_one({"job_id": job_id}, {"_id": 0})
    return job or {}
