from datetime import datetime
import io
import uuid

from fastapi import APIRouter, Depends, Query
from fastapi.responses import StreamingResponse

from app.database import get_db
from app.services.audit_service import log_event
from app.services.auth_service import require_role
from app.services.export_service import ExportType, generate_csv

router = APIRouter(prefix="/exports", tags=["exports"])


@router.get("/csv")
async def export_csv(
    type: ExportType = Query(...),
    current_user=Depends(require_role("admin")),
    db=Depends(get_db),
):
    csv_content, filename = await generate_csv(db, type)

    export_id = str(uuid.uuid4())
    await db.csv_exports.insert_one(
        {
            "export_id": export_id,
            "requested_by": str(current_user.id),
            "type": type,
            "file_ref": filename,
            "status": "completed",
            "created_at": datetime.utcnow(),
        }
    )
    await log_event(
        db,
        str(current_user.id),
        "CSV_EXPORT",
        "export",
        export_id,
        {"type": type, "filename": filename},
    )

    return StreamingResponse(
        iter([csv_content]),
        media_type="text/csv",
        headers={"Content-Disposition": f"attachment; filename={filename}"},
    )


@router.get("/available-types")
async def available_types(current_user=Depends(require_role("admin"))):
    return {
        "types": [
            {
                "id": "interns",
                "label": "All Intern Profiles",
                "description": "Skills, domains, and statuses for all interns",
            },
            {
                "id": "teams",
                "label": "All Teams",
                "description": "Team details with live member counts",
            },
            {
                "id": "placements",
                "label": "Active Placements",
                "description": "All active intern-team assignments",
            },
            {
                "id": "recommendations",
                "label": "AI Recommendations",
                "description": "All AI matching recommendations and decisions",
            },
            {
                "id": "audit",
                "label": "Audit Log",
                "description": "Last 5000 audit events",
            },
        ]
    }
