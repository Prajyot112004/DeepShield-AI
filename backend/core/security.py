import io
import re
from typing import Tuple
from PIL import Image, UnidentifiedImageError
from fastapi import HTTPException, status

ALLOWED_MIME_TYPES = {
    "image/jpeg": [b"\xff\xd8\xff"],
    "image/png": [b"\x89PNG\r\n\x1a\n"],
    "image/webp": [b"RIFF"],  # RIFF....WEBP
}

# Pillow decompression bomb limit (e.g. 50 megapixels)
Image.MAX_IMAGE_PIXELS = 50_000_000


def sanitize_filename(filename: str) -> str:
    """Sanitize original filename to prevent path traversal or unwanted characters."""
    filename = filename.replace("\\", "/").split("/")[-1]
    # Remove characters that aren't alphanumeric, dot, dash, underscore
    sanitized = re.sub(r"[^a-zA-Z0-9._-]", "_", filename)
    if not sanitized or sanitized.startswith("."):
        sanitized = f"upload_{sanitized}"
    return sanitized[:128]


def validate_image_bytes(data: bytes, max_mb: int = 15, max_dim: int = 4096) -> Tuple[str, int, int]:
    """
    Validates:
    1. Size limit
    2. Magic bytes / header inspection
    3. Safe Pillow image decode
    4. Image dimensions
    Returns: (detected_format, width, height)
    """
    if len(data) == 0:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Uploaded file is empty."
        )

    if len(data) > max_mb * 1024 * 1024:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail=f"File exceeds maximum allowed size of {max_mb}MB."
        )

    # Check magic bytes
    detected_mime = None
    if data.startswith(b"\xff\xd8\xff"):
        detected_mime = "image/jpeg"
    elif data.startswith(b"\x89PNG\r\n\x1a\n"):
        detected_mime = "image/png"
    elif data.startswith(b"RIFF") and len(data) > 12 and data[8:12] == b"WEBP":
        detected_mime = "image/webp"

    if not detected_mime:
        raise HTTPException(
            status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
            detail="Unsupported or unrecognized file format. Only JPEG, PNG, and WEBP images are supported."
        )

    try:
        with Image.open(io.BytesIO(data)) as img:
            img.verify()
    except (UnidentifiedImageError, Exception) as e:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=f"Image decoding failed or corrupted image content: {str(e)}"
        )

    # Re-open after verify() to inspect properties safely
    try:
        with Image.open(io.BytesIO(data)) as img:
            width, height = img.size
            img_format = img.format or detected_mime.split("/")[-1].upper()
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=f"Unable to read image dimensions: {str(e)}"
        )

    if width > max_dim or height > max_dim:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Image dimensions ({width}x{height}) exceed maximum allowed dimension ({max_dim}px)."
        )

    if width < 32 or height < 32:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Image is too small ({width}x{height}). Minimum required size is 32x32px."
        )

    return img_format, width, height
