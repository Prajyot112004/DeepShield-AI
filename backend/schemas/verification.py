from pydantic import BaseModel
from typing import Optional


class VerificationResponse(BaseModel):
    analysis_id: str
    matched: bool
    submitted_sha256: str
    recorded_sha256: Optional[str] = None
    verification: str
    authenticity_proven: bool = False
