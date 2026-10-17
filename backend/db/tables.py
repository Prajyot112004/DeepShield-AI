import uuid
from datetime import datetime, timezone
from sqlalchemy import (
    Column,
    String,
    Integer,
    Float,
    Boolean,
    DateTime,
    Text,
    ForeignKey,
    JSON,
)
from sqlalchemy.orm import relationship
from .session import Base


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


class AnalysisRecord(Base):
    __tablename__ = "analyses"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    created_at = Column(DateTime(timezone=True), default=utc_now, nullable=False, index=True)
    original_filename = Column(String(255), nullable=False)
    sha256 = Column(String(64), nullable=False, index=True)
    file_size_bytes = Column(Integer, nullable=False)
    mime_type = Column(String(64), nullable=False)
    width = Column(Integer, nullable=True)
    height = Column(Integer, nullable=True)

    # Primary Neural Model (XceptionNet)
    primary_model = Column(String(64), default="XceptionNet-v1", nullable=False)
    primary_prediction = Column(String(32), nullable=True)  # Real / Fake / Inconclusive
    primary_fake_probability = Column(Float, nullable=True)

    # Secondary Neural Model (ResNet-18)
    secondary_model = Column(String(64), nullable=True)  # ResNet-18
    secondary_prediction = Column(String(32), nullable=True)
    secondary_fake_probability = Column(Float, nullable=True)
    model_agreement = Column(Boolean, nullable=True)

    # Forensic Metadata Engine
    forensic_engine_version = Column(String(64), default="forensics-v1", nullable=False)
    forensic_findings_json = Column(JSON, default=list, nullable=False)

    # Storage references
    gradcam_storage_key = Column(String(255), nullable=True)
    report_storage_key = Column(String(255), nullable=True)
    original_storage_key = Column(String(255), nullable=True)

    # Status: pending / completed / failed
    processing_status = Column(String(32), default="completed", nullable=False, index=True)
    error_message = Column(Text, nullable=True)

    # Relationships
    verifications = relationship("VerificationEvent", back_populates="analysis", cascade="all, delete-orphan")


class VerificationEvent(Base):
    __tablename__ = "verification_events"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    analysis_id = Column(String(36), ForeignKey("analyses.id", ondelete="CASCADE"), nullable=False, index=True)
    checked_at = Column(DateTime(timezone=True), default=utc_now, nullable=False)
    submitted_sha256 = Column(String(64), nullable=False)
    matched = Column(Boolean, nullable=False)

    analysis = relationship("AnalysisRecord", back_populates="verifications")
