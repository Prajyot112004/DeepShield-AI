import uuid
from datetime import datetime, timezone
from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status
from fastapi.responses import FileResponse, Response
from sqlalchemy.orm import Session
from backend.core.config import get_settings
from backend.core.security import validate_image_bytes, sanitize_filename
from backend.core.logging import logger
from backend.db.session import get_db
from backend.db.tables import AnalysisRecord
from backend.db.repositories import AnalysisRepository
from backend.schemas.analysis import AnalysisResponse, FileInfo, NeuralResponse, ForensicsResponse
from backend.services.hashing import sha256_bytes
from backend.services.inference import run_neural_inference
from backend.services.forensics import analyze_image_forensics
from backend.services.gradcam import create_gradcam_visual
from backend.services.report_service import generate_forensic_pdf_report
from backend.services.storage import (
    save_uploaded_file,
    save_gradcam_image,
    save_pdf_report,
    get_gradcam_filepath,
    delete_analysis_storage,
)

router = APIRouter(prefix="/analyses", tags=["Analysis"])


@router.post("", response_model=AnalysisResponse, status_code=status.HTTP_201_CREATED)
async def create_analysis(
    file: UploadFile = File(..., description="JPEG, PNG, or WEBP facial image"),
    run_resnet: bool = Form(True, description="Run ResNet-18 comparison model"),
    generate_gradcam: bool = Form(True, description="Generate Grad-CAM attribution map"),
    db: Session = Depends(get_db),
):
    settings = get_settings()

    # 1. Read raw byte stream
    file_bytes = await file.read()
    raw_filename = file.filename or "uploaded_image.jpg"
    sanitized_name = sanitize_filename(raw_filename)

    # 2. Compute SHA-256 BEFORE any decoding or alteration
    digest = sha256_bytes(file_bytes)

    # 3. Validate image content & format
    img_format, width, height = validate_image_bytes(
        file_bytes,
        max_mb=settings.MAX_UPLOAD_MB,
        max_dim=settings.MAX_IMAGE_DIMENSION,
    )
    mime_type = file.content_type or f"image/{img_format.lower()}"

    analysis_id = str(uuid.uuid4())
    logger.info(f"Processing analysis {analysis_id} for {sanitized_name} ({len(file_bytes)} bytes)")

    # 4. Neural inference
    neural_out = run_neural_inference(file_bytes, run_resnet=run_resnet)

    # 5. Independent forensic metadata engine
    forensics_out = analyze_image_forensics(file_bytes)

    # 6. Optional Grad-CAM visual generation
    gradcam_storage_key = None
    gradcam_url = None
    if generate_gradcam:
        try:
            gradcam_bytes = create_gradcam_visual(file_bytes, model_choice="xception")
            gradcam_storage_key = save_gradcam_image(analysis_id, gradcam_bytes)
            gradcam_url = f"/api/v1/analyses/{analysis_id}/gradcam"
        except Exception as e:
            logger.error(f"Grad-CAM generation failed for {analysis_id}: {e}")

    # 7. Optional upload file persistence
    original_storage_key = save_uploaded_file(analysis_id, sanitized_name, file_bytes)

    # 8. Save Analysis Record into Database
    p_result = neural_out["primary"]
    s_result = neural_out.get("secondary")

    record = AnalysisRecord(
        id=analysis_id,
        created_at=datetime.now(timezone.utc),
        original_filename=sanitized_name,
        sha256=digest,
        file_size_bytes=len(file_bytes),
        mime_type=mime_type,
        width=width,
        height=height,
        primary_model=p_result["model"],
        primary_prediction=p_result["prediction"],
        primary_fake_probability=p_result["fake_probability"],
        secondary_model=s_result["model"] if s_result else None,
        secondary_prediction=s_result["prediction"] if s_result else None,
        secondary_fake_probability=s_result["fake_probability"] if s_result else None,
        model_agreement=neural_out.get("agreement"),
        forensic_engine_version=forensics_out["engine_version"],
        forensic_findings_json=forensics_out["findings"],
        gradcam_storage_key=gradcam_storage_key,
        original_storage_key=original_storage_key,
        processing_status="completed",
    )

    # 9. Generate and save PDF report
    try:
        gradcam_path = get_gradcam_filepath(gradcam_storage_key) if gradcam_storage_key else None
        pdf_bytes = generate_forensic_pdf_report(record, gradcam_path)
        report_key = save_pdf_report(analysis_id, pdf_bytes)
        record.report_storage_key = report_key
    except Exception as e:
        logger.error(f"PDF report generation failed for {analysis_id}: {e}")

    AnalysisRepository.create(db, record)

    return AnalysisResponse(
        analysis_id=analysis_id,
        status="completed",
        created_at=record.created_at.isoformat(),
        file=FileInfo(
            name=sanitized_name,
            sha256=digest,
            width=width,
            height=height,
            size_bytes=len(file_bytes),
            mime_type=mime_type,
        ),
        neural=NeuralResponse(
            primary=neural_out["primary"],
            secondary=neural_out.get("secondary"),
            agreement=neural_out.get("agreement"),
        ),
        forensics=ForensicsResponse(
            engine_version=forensics_out["engine_version"],
            metadata=forensics_out["metadata"],
            findings=forensics_out["findings"],
        ),
        gradcam_url=gradcam_url,
        report_url=f"/api/v1/analyses/{analysis_id}/report",
    )


@router.get("/{analysis_id}", response_model=AnalysisResponse)
def get_analysis_detail(analysis_id: str, db: Session = Depends(get_db)):
    record = AnalysisRepository.get_by_id(db, analysis_id)
    if not record:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Analysis record with ID '{analysis_id}' not found.",
        )

    settings = get_settings()
    p_fake = record.primary_fake_probability or 0.0
    primary_dict = {
        "model": record.primary_model,
        "version": "legacy_xception-v1",
        "prediction": record.primary_prediction or "inconclusive",
        "fake_probability": round(p_fake, 4),
        "real_probability": round(1.0 - p_fake, 4),
        "threshold": settings.DEFAULT_DECISION_THRESHOLD,
        "inconclusive_zone": [settings.INCONCLUSIVE_LOWER_THRESHOLD, settings.INCONCLUSIVE_UPPER_THRESHOLD],
    }

    secondary_dict = None
    if record.secondary_model:
        s_fake = record.secondary_fake_probability or 0.0
        secondary_dict = {
            "model": record.secondary_model,
            "version": "resnet18-v1",
            "prediction": record.secondary_prediction or "inconclusive",
            "fake_probability": round(s_fake, 4),
            "real_probability": round(1.0 - s_fake, 4),
            "threshold": settings.DEFAULT_DECISION_THRESHOLD,
            "inconclusive_zone": [settings.INCONCLUSIVE_LOWER_THRESHOLD, settings.INCONCLUSIVE_UPPER_THRESHOLD],
        }

    return AnalysisResponse(
        analysis_id=record.id,
        status=record.processing_status,
        created_at=record.created_at.isoformat(),
        file=FileInfo(
            name=record.original_filename,
            sha256=record.sha256,
            width=record.width,
            height=record.height,
            size_bytes=record.file_size_bytes,
            mime_type=record.mime_type,
        ),
        neural=NeuralResponse(
            primary=primary_dict,
            secondary=secondary_dict,
            agreement=record.model_agreement,
        ),
        forensics=ForensicsResponse(
            engine_version=record.forensic_engine_version,
            metadata={
                "format": record.mime_type.split("/")[-1].upper(),
                "width": record.width,
                "height": record.height,
            },
            findings=record.forensic_findings_json or [],
        ),
        gradcam_url=f"/api/v1/analyses/{record.id}/gradcam" if record.gradcam_storage_key else None,
        report_url=f"/api/v1/analyses/{record.id}/report",
    )


@router.get("/{analysis_id}/gradcam")
def get_gradcam_image(analysis_id: str, db: Session = Depends(get_db)):
    record = AnalysisRepository.get_by_id(db, analysis_id)
    if not record or not record.gradcam_storage_key:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Grad-CAM visualization not available for this analysis.",
        )

    file_path = get_gradcam_filepath(record.gradcam_storage_key)
    if not file_path:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Grad-CAM visual file missing on disk.",
        )

    return FileResponse(file_path, media_type="image/png")


@router.delete("/{analysis_id}")
def delete_analysis(analysis_id: str, db: Session = Depends(get_db)):
    record = AnalysisRepository.get_by_id(db, analysis_id)
    if not record:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Analysis with ID '{analysis_id}' not found.",
        )

    # Delete storage files on disk
    delete_analysis_storage(analysis_id)

    # Delete database record
    AnalysisRepository.delete(db, analysis_id)

    return {"deleted": True, "analysis_id": analysis_id}
