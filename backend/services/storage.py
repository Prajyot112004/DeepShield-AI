import os
from pathlib import Path
from typing import Optional
from backend.core.config import get_settings
from backend.core.logging import logger
from backend.core.security import sanitize_filename


def save_uploaded_file(analysis_id: str, original_filename: str, file_bytes: bytes) -> Optional[str]:
    """Saves raw uploaded image if configured to retain uploads."""
    settings = get_settings()
    if not settings.RETAIN_ORIGINAL_UPLOADS:
        return None

    sanitized = sanitize_filename(original_filename)
    filename = f"{analysis_id}_{sanitized}"
    target_path = settings.uploads_path / filename

    with open(target_path, "wb") as f:
        f.write(file_bytes)

    logger.info(f"Saved original upload to {target_path}")
    return filename


def save_gradcam_image(analysis_id: str, image_bytes: bytes) -> str:
    """Saves generated Grad-CAM comparison image."""
    settings = get_settings()
    filename = f"{analysis_id}_gradcam.png"
    target_path = settings.gradcam_path / filename

    with open(target_path, "wb") as f:
        f.write(image_bytes)

    logger.info(f"Saved Grad-CAM image to {target_path}")
    return filename


def save_pdf_report(analysis_id: str, pdf_bytes: bytes) -> str:
    """Saves generated PDF forensic report."""
    settings = get_settings()
    filename = f"{analysis_id}_report.pdf"
    target_path = settings.reports_path / filename

    with open(target_path, "wb") as f:
        f.write(pdf_bytes)

    logger.info(f"Saved PDF report to {target_path}")
    return filename


def get_gradcam_filepath(storage_key: str) -> Optional[Path]:
    if not storage_key:
        return None
    settings = get_settings()
    p = settings.gradcam_path / storage_key
    return p if p.exists() else None


def get_report_filepath(storage_key: str) -> Optional[Path]:
    if not storage_key:
        return None
    settings = get_settings()
    p = settings.reports_path / storage_key
    return p if p.exists() else None


def delete_analysis_storage(analysis_id: str) -> None:
    """Deletes all disk files associated with an analysis ID."""
    settings = get_settings()
    for directory in [settings.uploads_path, settings.gradcam_path, settings.reports_path]:
        for file in directory.glob(f"{analysis_id}*"):
            try:
                file.unlink()
                logger.info(f"Deleted file {file}")
            except Exception as e:
                logger.warning(f"Failed to delete {file}: {e}")
