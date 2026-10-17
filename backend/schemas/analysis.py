from typing import List, Optional, Dict, Any
from datetime import datetime
from pydantic import BaseModel, Field


class FileInfo(BaseModel):
    name: str
    sha256: str
    width: Optional[int] = None
    height: Optional[int] = None
    size_bytes: int
    mime_type: str


class NeuralModelResult(BaseModel):
    model: str
    version: str
    prediction: str  # real / fake / inconclusive
    fake_probability: float
    real_probability: float
    threshold: float = 0.50
    inconclusive_zone: List[float] = [0.45, 0.55]


class NeuralResponse(BaseModel):
    primary: NeuralModelResult
    secondary: Optional[NeuralModelResult] = None
    agreement: Optional[bool] = None


class FindingItem(BaseModel):
    code: str
    severity: str  # informational / low / medium / high
    title: str
    description: str
    origin_proof: bool = False
    evidence: Optional[str] = None


class ForensicsResponse(BaseModel):
    engine_version: str = "forensics-v1"
    metadata: Dict[str, Any]
    findings: List[FindingItem]


class AnalysisResponse(BaseModel):
    analysis_id: str
    status: str = "completed"
    created_at: str
    file: FileInfo
    neural: NeuralResponse
    forensics: ForensicsResponse
    gradcam_url: Optional[str] = None
    report_url: Optional[str] = None


class AnalysisListItem(BaseModel):
    id: str
    created_at: str
    original_filename: str
    sha256: str
    file_size_bytes: int
    width: Optional[int]
    height: Optional[int]
    primary_model: str
    primary_prediction: Optional[str]
    primary_fake_probability: Optional[float]
    secondary_model: Optional[str]
    secondary_prediction: Optional[str]
    model_agreement: Optional[bool]
    processing_status: str
    has_gradcam: bool
    has_report: bool


class AnalysisListResponse(BaseModel):
    items: List[AnalysisListItem]
    total: int
    skip: int
    limit: int
