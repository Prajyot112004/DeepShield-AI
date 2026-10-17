from typing import Optional, List, Tuple
from datetime import datetime
from sqlalchemy.orm import Session
from sqlalchemy import desc, func
from .tables import AnalysisRecord, VerificationEvent


class AnalysisRepository:
    @staticmethod
    def create(db: Session, record: AnalysisRecord) -> AnalysisRecord:
        db.add(record)
        db.commit()
        db.refresh(record)
        return record

    @staticmethod
    def get_by_id(db: Session, analysis_id: str) -> Optional[AnalysisRecord]:
        return db.query(AnalysisRecord).filter(AnalysisRecord.id == analysis_id).first()

    @staticmethod
    def get_by_sha256(db: Session, sha256_hash: str) -> Optional[AnalysisRecord]:
        return db.query(AnalysisRecord).filter(AnalysisRecord.sha256 == sha256_hash).first()

    @staticmethod
    def list(
        db: Session,
        skip: int = 0,
        limit: int = 20,
        status: Optional[str] = None,
        date_from: Optional[datetime] = None,
        date_to: Optional[datetime] = None,
    ) -> Tuple[List[AnalysisRecord], int]:
        query = db.query(AnalysisRecord)

        if status:
            query = query.filter(AnalysisRecord.processing_status == status)
        if date_from:
            query = query.filter(AnalysisRecord.created_at >= date_from)
        if date_to:
            query = query.filter(AnalysisRecord.created_at <= date_to)

        total = query.count()
        records = (
            query.order_by(desc(AnalysisRecord.created_at))
            .offset(skip)
            .limit(limit)
            .all()
        )
        return records, total

    @staticmethod
    def delete(db: Session, analysis_id: str) -> bool:
        record = db.query(AnalysisRecord).filter(AnalysisRecord.id == analysis_id).first()
        if not record:
            return False
        db.delete(record)
        db.commit()
        return True


class VerificationRepository:
    @staticmethod
    def record_event(
        db: Session, analysis_id: str, submitted_sha256: str, matched: bool
    ) -> VerificationEvent:
        event = VerificationEvent(
            analysis_id=analysis_id,
            submitted_sha256=submitted_sha256,
            matched=matched,
        )
        db.add(event)
        db.commit()
        db.refresh(event)
        return event

    @staticmethod
    def list_by_analysis(db: Session, analysis_id: str) -> List[VerificationEvent]:
        return (
            db.query(VerificationEvent)
            .filter(VerificationEvent.analysis_id == analysis_id)
            .order_by(desc(VerificationEvent.checked_at))
            .all()
        )
