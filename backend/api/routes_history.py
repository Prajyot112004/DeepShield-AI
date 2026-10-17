from typing import Optional
from datetime import datetime
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from backend.db.session import get_db
from backend.db.repositories import AnalysisRepository
from backend.schemas.analysis import AnalysisListResponse, AnalysisListItem

router = APIRouter(prefix="/analyses", tags=["History"])


@router.get("", response_model=AnalysisListResponse)
def list_analyses_history(
    skip: int = Query(0, ge=0),
    limit: int = Query(20, ge=1, le=100),
    status: Optional[str] = Query(None, description="Filter by status (completed, failed)"),
    date_from: Optional[str] = Query(None, description="ISO date string start filter"),
    date_to: Optional[str] = Query(None, description="ISO date string end filter"),
    db: Session = Depends(get_db),
):
    df = None
    dt = None
    if date_from:
        try:
            df = datetime.fromisoformat(date_from)
        except ValueError:
            pass
    if date_to:
        try:
            dt = datetime.fromisoformat(date_to)
        except ValueError:
            pass

    records, total = AnalysisRepository.list(
        db=db,
        skip=skip,
        limit=limit,
        status=status,
        date_from=df,
        date_to=dt,
    )

    items = []
    for r in records:
        items.append(
            AnalysisListItem(
                id=r.id,
                created_at=r.created_at.isoformat(),
                original_filename=r.original_filename,
                sha256=r.sha256,
                file_size_bytes=r.file_size_bytes,
                width=r.width,
                height=r.height,
                primary_model=r.primary_model,
                primary_prediction=r.primary_prediction,
                primary_fake_probability=r.primary_fake_probability,
                secondary_model=r.secondary_model,
                secondary_prediction=r.secondary_prediction,
                model_agreement=r.model_agreement,
                processing_status=r.processing_status,
                has_gradcam=bool(r.gradcam_storage_key),
                has_report=bool(r.report_storage_key),
            )
        )

    return AnalysisListResponse(
        items=items,
        total=total,
        skip=skip,
        limit=limit,
    )
