from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import FileResponse, Response
from sqlalchemy.orm import Session
from backend.db.session import get_db
from backend.db.repositories import AnalysisRepository
from backend.services.storage import get_report_filepath, get_gradcam_filepath, save_pdf_report
from backend.services.report_service import generate_forensic_pdf_report

router = APIRouter(prefix="/analyses", tags=["Reports"])


@router.get("/{analysis_id}/report")
def download_pdf_report(analysis_id: str, db: Session = Depends(get_db)):
    record = AnalysisRepository.get_by_id(db, analysis_id)
    if not record:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Analysis with ID '{analysis_id}' not found.",
        )

    # Check if report already exists on disk
    if record.report_storage_key:
        report_path = get_report_filepath(record.report_storage_key)
        if report_path and report_path.exists():
            return FileResponse(
                path=report_path,
                media_type="application/pdf",
                filename=f"DeepShield_Forensic_Report_{record.id[:8]}.pdf",
            )

    # Regenerate report on the fly if needed
    gradcam_path = get_gradcam_filepath(record.gradcam_storage_key) if record.gradcam_storage_key else None
    pdf_bytes = generate_forensic_pdf_report(record, gradcam_path)
    new_key = save_pdf_report(analysis_id, pdf_bytes)
    record.report_storage_key = new_key
    db.commit()

    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={
            "Content-Disposition": f'attachment; filename="DeepShield_Forensic_Report_{record.id[:8]}.pdf"'
        },
    )
