import io
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, Any, Optional
from reportlab.lib.pagesizes import letter
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle,
    Image as RLImage,
    KeepTogether,
    HRFlowable,
)
from backend.core.config import get_settings


def generate_forensic_pdf_report(
    analysis_record: Any,
    gradcam_image_path: Optional[Path] = None,
) -> bytes:
    """
    Generates a formal, multi-page ReportLab PDF forensic report.
    Adheres strictly to the guidelines:
    - Title: DeepShield AI — Digital Image Forensic Analysis Report
    - Separates Neural Predictions, Forensic Heuristics, and Cryptographic SHA-256 Integrity
    - Includes prominent scientific and legal limitations disclaimers.
    """
    settings = get_settings()
    buffer = io.BytesIO()

    doc = SimpleDocTemplate(
        buffer,
        pagesize=letter,
        rightMargin=40,
        leftMargin=40,
        topMargin=40,
        bottomMargin=40,
    )

    styles = getSampleStyleSheet()

    # Custom Palette
    c_primary = colors.HexColor("#0f172a")      # Slate 900
    c_accent = colors.HexColor("#3b82f6")       # Blue 500
    c_danger = colors.HexColor("#ef4444")       # Red 500
    c_success = colors.HexColor("#10b981")      # Green 500
    c_warning = colors.HexColor("#f59e0b")      # Amber 500
    c_muted = colors.HexColor("#64748b")        # Slate 500
    c_card_bg = colors.HexColor("#f8fafc")      # Slate 50
    c_border = colors.HexColor("#e2e8f0")       # Slate 200

    # Custom Typography Styles
    title_style = ParagraphStyle(
        "DocTitle",
        parent=styles["Normal"],
        fontName="Helvetica-Bold",
        fontSize=20,
        leading=24,
        textColor=c_primary,
    )
    subtitle_style = ParagraphStyle(
        "DocSubtitle",
        parent=styles["Normal"],
        fontName="Helvetica",
        fontSize=10,
        leading=14,
        textColor=c_muted,
    )
    heading_style = ParagraphStyle(
        "SectionHeading",
        parent=styles["Heading2"],
        fontName="Helvetica-Bold",
        fontSize=12,
        leading=16,
        textColor=c_primary,
        spaceBefore=14,
        spaceAfter=6,
    )
    body_style = ParagraphStyle(
        "BodyDark",
        parent=styles["Normal"],
        fontName="Helvetica",
        fontSize=9,
        leading=13,
        textColor=c_primary,
    )
    code_style = ParagraphStyle(
        "HashMono",
        parent=styles["Normal"],
        fontName="Courier",
        fontSize=8,
        leading=10,
        textColor=colors.HexColor("#1e293b"),
    )
    disclaimer_style = ParagraphStyle(
        "DisclaimerText",
        parent=styles["Normal"],
        fontName="Helvetica-Oblique",
        fontSize=7.5,
        leading=11,
        textColor=c_muted,
    )

    story = []

    # 1. Header Banner
    story.append(Paragraph("DeepShield AI", title_style))
    story.append(Paragraph("DIGITAL IMAGE FORENSIC ANALYSIS & INTEGRITY REPORT", subtitle_style))
    story.append(Spacer(1, 8))
    story.append(HRFlowable(width="100%", thickness=1.5, color=c_accent, spaceBefore=2, spaceAfter=12))

    # 2. Metadata & Certificate Summary Table
    created_str = (
        analysis_record.created_at.strftime("%Y-%m-%d %H:%M:%S UTC")
        if isinstance(analysis_record.created_at, datetime)
        else str(analysis_record.created_at)
    )

    summary_data = [
        [
            Paragraph("<b>Report Identifier:</b>", body_style),
            Paragraph(f"<font color='#2563eb'>{analysis_record.id}</font>", code_style),
            Paragraph("<b>Analysis Date (UTC):</b>", body_style),
            Paragraph(created_str, body_style),
        ],
        [
            Paragraph("<b>Original Filename:</b>", body_style),
            Paragraph(analysis_record.original_filename, body_style),
            Paragraph("<b>File Size:</b>", body_style),
            Paragraph(f"{round(analysis_record.file_size_bytes / 1024, 1)} KB", body_style),
        ],
        [
            Paragraph("<b>Image Dimensions:</b>", body_style),
            Paragraph(f"{analysis_record.width} x {analysis_record.height} px", body_style),
            Paragraph("<b>Detected Media Type:</b>", body_style),
            Paragraph(analysis_record.mime_type, body_style),
        ],
    ]

    summary_table = Table(summary_data, colWidths=[120, 160, 120, 130])
    summary_table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), c_card_bg),
        ("GRID", (0, 0), (-1, -1), 0.5, c_border),
        ("TOPPADDING", (0, 0), (-1, -1), 4),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
        ("LEFTPADDING", (0, 0), (-1, -1), 6),
        ("RIGHTPADDING", (0, 0), (-1, -1), 6),
    ]))
    story.append(summary_table)
    story.append(Spacer(1, 12))

    # 3. Cryptographic Byte Integrity Section
    story.append(Paragraph("1. Cryptographic File Integrity (Pre-Decode SHA-256)", heading_style))
    story.append(Paragraph(
        "Computed directly from the raw uploaded byte stream before image decompression, rotation, or cropping. "
        "A 1-byte difference in the file produces a completely different digest.",
        disclaimer_style,
    ))
    story.append(Spacer(1, 4))

    hash_data = [
        [
            Paragraph("<b>SHA-256 Digest:</b>", body_style),
            Paragraph(analysis_record.sha256, code_style),
        ],
        [
            Paragraph("<b>Verification URL:</b>", body_style),
            Paragraph(f"{settings.REPORT_BASE_URL}/verify.html?id={analysis_record.id}", code_style),
        ]
    ]
    hash_table = Table(hash_data, colWidths=[120, 410])
    hash_table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#eff6ff")),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#bfdbfe")),
        ("PADDING", (0, 0), (-1, -1), 5),
    ]))
    story.append(hash_table)
    story.append(Spacer(1, 14))

    # 4. Neural Classification Engine
    story.append(Paragraph("2. Neural Model Deepfake Classifications", heading_style))

    # Format predictions with color highlights
    def format_pred(pred: Optional[str]) -> str:
        if not pred:
            return "N/A"
        if pred.lower() == "fake":
            return "<font color='#dc2626'><b>FAKE (Manipulated)</b></font>"
        elif pred.lower() == "real":
            return "<font color='#16a34a'><b>REAL (Authentic)</b></font>"
        return "<font color='#d97706'><b>INCONCLUSIVE (Borderline)</b></font>"

    x_prob = f"{analysis_record.primary_fake_probability * 100:.1f}%" if analysis_record.primary_fake_probability is not None else "N/A"
    r_prob = f"{analysis_record.secondary_fake_probability * 100:.1f}%" if analysis_record.secondary_fake_probability is not None else "Not run"
    agreement_str = (
        "AGREE" if analysis_record.model_agreement is True
        else ("DISAGREE" if analysis_record.model_agreement is False else "Comparison Not Run")
    )

    neural_data = [
        [
            Paragraph("<b>Model Detector</b>", body_style),
            Paragraph("<b>Prediction</b>", body_style),
            Paragraph("<b>Estimated Fake Probability</b>", body_style),
            Paragraph("<b>Calibrated Threshold</b>", body_style),
        ],
        [
            Paragraph(f"<b>Primary:</b> {analysis_record.primary_model}", body_style),
            Paragraph(format_pred(analysis_record.primary_prediction), body_style),
            Paragraph(x_prob, body_style),
            Paragraph("0.50 (Margin: 0.45 - 0.55)", body_style),
        ],
        [
            Paragraph(f"<b>Secondary:</b> {analysis_record.secondary_model or 'None'}", body_style),
            Paragraph(format_pred(analysis_record.secondary_prediction), body_style),
            Paragraph(r_prob, body_style),
            Paragraph("0.50 (Margin: 0.45 - 0.55)", body_style),
        ],
        [
            Paragraph("<b>Detector Agreement:</b>", body_style),
            Paragraph(f"<b>{agreement_str}</b>", body_style),
            Paragraph("", body_style),
            Paragraph("", body_style),
        ]
    ]

    neural_table = Table(neural_data, colWidths=[150, 140, 130, 110])
    neural_table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#e2e8f0")),
        ("BACKGROUND", (0, 1), (-1, -1), c_card_bg),
        ("GRID", (0, 0), (-1, -1), 0.5, c_border),
        ("PADDING", (0, 0), (-1, -1), 5),
    ]))
    story.append(neural_table)
    story.append(Spacer(1, 14))

    # 5. Metadata and Artifact Heuristic Findings
    story.append(Paragraph("3. Forensic Metadata & Artifact Heuristics", heading_style))

    findings_list = analysis_record.forensic_findings_json or []
    if findings_list:
        findings_rows = [
            [
                Paragraph("<b>Signal Code</b>", body_style),
                Paragraph("<b>Severity</b>", body_style),
                Paragraph("<b>Description & Forensic Observation</b>", body_style),
            ]
        ]
        for f in findings_list:
            sev = f.get("severity", "informational").upper()
            sev_color = "#dc2626" if sev == "HIGH" else ("#d97706" if sev == "MEDIUM" else "#2563eb")
            findings_rows.append([
                Paragraph(f.get("code", "OBSERVATION"), code_style),
                Paragraph(f"<font color='{sev_color}'><b>{sev}</b></font>", body_style),
                Paragraph(f"<b>{f.get('title', '')}</b>: {f.get('description', '')}", body_style),
            ])

        findings_table = Table(findings_rows, colWidths=[130, 70, 330])
        findings_table.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#e2e8f0")),
            ("BACKGROUND", (0, 1), (-1, -1), c_card_bg),
            ("GRID", (0, 0), (-1, -1), 0.5, c_border),
            ("PADDING", (0, 0), (-1, -1), 4),
        ]))
        story.append(findings_table)
    else:
        story.append(Paragraph("No significant anomalous metadata markers observed.", body_style))

    story.append(Spacer(1, 14))

    # 6. Grad-CAM Visualization (if present)
    if gradcam_image_path and gradcam_image_path.exists():
        story.append(Paragraph("4. Explainable AI: Grad-CAM Feature Attribution", heading_style))
        story.append(Paragraph(
            "Visualization of convolutional feature activation gradients for the primary detector. "
            "Highlighted regions reflect image areas that most strongly influenced the neural model's prediction. "
            "Grad-CAM is an explanation aid, not localized proof of tampering.",
            disclaimer_style,
        ))
        story.append(Spacer(1, 6))
        # Keep visual within letter width (530 pt printable)
        img_flowable = RLImage(str(gradcam_image_path), width=510, height=185)
        story.append(img_flowable)
        story.append(Spacer(1, 14))

    # 7. Disclaimer & Scope Limitations
    story.append(KeepTogether([
        HRFlowable(width="100%", thickness=1, color=c_border, spaceBefore=8, spaceAfter=8),
        Paragraph("<b>CRITICAL NOTICE & SCOPE LIMITATIONS</b>", ParagraphStyle(
            "NoticeHeader", fontName="Helvetica-Bold", fontSize=8, leading=11, textColor=c_muted
        )),
        Paragraph(
            "1. <b>Probabilistic Nature:</b> Deep learning model outputs represent statistical estimates learned from training "
            "datasets and cannot guarantee absolute authenticity or synthetic origin.<br/>"
            "2. <b>Metadata Caveat:</b> The presence or absence of EXIF/quantization markers does not independently prove or disprove synthetic origin.<br/>"
            "3. <b>Hash Integrity:</b> The SHA-256 digest establishes byte identity against the original uploaded file only.<br/>"
            "4. <b>Legal Status:</b> This report is generated automatically by DeepShield AI for investigative review. It does not constitute a certified legal affidavit.",
            disclaimer_style
        ),
    ]))

    doc.build(story)
    return buffer.getvalue()
