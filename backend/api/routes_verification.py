from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status
from sqlalchemy.orm import Session
from backend.db.session import get_db
from backend.db.repositories import AnalysisRepository, VerificationRepository
from backend.schemas.verification import VerificationResponse
from backend.services.hashing import sha256_bytes, verify_sha256
from backend.core.logging import logger

router = APIRouter(prefix="/verifications", tags=["Verification"])


@router.post("", response_model=VerificationResponse)
async def verify_file_integrity(
    analysis_id: str = Form(..., description="Report or Analysis UUID to verify against"),
    file: UploadFile = File(..., description="The original suspect file to test"),
    db: Session = Depends(get_db),
):
    """
    Submits a file and compares its pre-decode SHA-256 digest against the stored record.
    Uses constant-time comparison (hmac.compare_digest) to prevent timing attacks.
    Records the event in the audit trail.
    """
    record = AnalysisRepository.get_by_id(db, analysis_id.strip())
    if not record:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Analysis record with ID '{analysis_id}' was not found in the integrity ledger.",
        )

    file_bytes = await file.read()
    if len(file_bytes) == 0:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Verification upload file is empty.",
        )

    submitted_hash = sha256_bytes(file_bytes)
    matched = verify_sha256(file_bytes, record.sha256)

    # Record verification event in ledger
    VerificationRepository.record_event(
        db=db,
        analysis_id=record.id,
        submitted_sha256=submitted_hash,
        matched=matched,
    )

    logger.info(f"Verification check for {record.id}: matched={matched}")

    if matched:
        message = (
            "Cryptographic Match Confirmed: Uploaded file bytes are byte-for-byte identical "
            "to the original image recorded in this report."
        )
    else:
        message = (
            "Integrity Mismatch: The submitted file has a different SHA-256 digest than "
            "the original image associated with this report ID. The file may have been modified, "
            "re-compressed, cropped, or is a different asset."
        )

    return VerificationResponse(
        analysis_id=record.id,
        matched=matched,
        submitted_sha256=submitted_hash,
        recorded_sha256=record.sha256,
        verification=message,
        authenticity_proven=False,  # Matching hash proves byte identity, NOT real-world authenticity
    )
