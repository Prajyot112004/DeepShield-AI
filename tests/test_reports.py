from datetime import datetime, timezone
from backend.db.tables import AnalysisRecord
from backend.services.report_service import generate_forensic_pdf_report


def test_generate_forensic_pdf_report():
    record = AnalysisRecord(
        id="unit-test-report-uuid-001",
        created_at=datetime.now(timezone.utc),
        original_filename="subject_portrait.png",
        sha256="abcd1234abcd1234abcd1234abcd1234abcd1234abcd1234abcd1234abcd1234",
        file_size_bytes=24500,
        mime_type="image/png",
        width=512,
        height=512,
        primary_model="XceptionNet",
        primary_prediction="fake",
        primary_fake_probability=0.87,
        secondary_model="ResNet-18",
        secondary_prediction="fake",
        secondary_fake_probability=0.81,
        model_agreement=True,
        forensic_findings_json=[
            {
                "code": "MISSING_EXIF",
                "severity": "informational",
                "title": "EXIF Tags Missing",
                "description": "Standard for web-optimized images.",
            }
        ],
    )

    pdf_bytes = generate_forensic_pdf_report(record, None)
    assert isinstance(pdf_bytes, bytes)
    assert len(pdf_bytes) > 1000
    assert pdf_bytes.startswith(b"%PDF")
