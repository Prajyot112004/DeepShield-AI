import io
import math
from typing import Dict, Any, List
import numpy as np
import cv2
from PIL import Image, ExifTags


def analyze_image_forensics(image_bytes: bytes) -> Dict[str, Any]:
    """
    Independent forensic engine that inspects:
    1. EXIF data & camera/software signatures
    2. Container/format, dimensions, and aspect ratio
    3. ICC color profile presence
    4. JPEG quantization tables and compression quality (if applicable)
    5. Laplacian variance (high-frequency sharpness / blur / noise texture)
    6. Color channel distribution statistics

    Adheres strictly to the forensic guidelines:
    Findings provide descriptive indicators and caveats; NO metadata finding is claimed
    as absolute proof of AI generation (origin_proof: false).
    """
    findings: List[Dict[str, Any]] = []

    # Open with PIL
    pil_img = Image.open(io.BytesIO(image_bytes))
    width, height = pil_img.size
    img_format = pil_img.format or "UNKNOWN"
    color_mode = pil_img.mode

    # Convert to OpenCV RGB and Grayscale for signal analysis
    img_array = np.array(pil_img.convert("RGB"))
    gray_array = cv2.cvtColor(img_array, cv2.COLOR_RGB2GRAY)

    # 1. EXIF Inspection
    raw_exif = pil_img.getexif()
    exif_present = False
    exif_details = {}

    if raw_exif and len(raw_exif) > 0:
        exif_present = True
        for tag_id, value in raw_exif.items():
            tag_name = ExifTags.TAGS.get(tag_id, str(tag_id))
            # Sanitize and omit binary/GPS data for privacy
            if tag_name not in ["GPSInfo", "MakerNote", "UserComment"] and isinstance(value, (str, int, float)):
                exif_details[tag_name] = str(value)[:100]

        software_tag = exif_details.get("Software", "").lower()
        make_tag = exif_details.get("Make", "").lower()

        if any(ai_term in software_tag for ai_term in ["photoshop", "gimp", "stable", "midjourney", "dall-e"]):
            findings.append({
                "code": "IMAGE_EDITING_SOFTWARE",
                "severity": "medium",
                "title": "Editing Software Tag Detected",
                "description": f"Software tag identifies potential digital manipulation or rendering ({exif_details.get('Software')}).",
                "origin_proof": False,
                "evidence": exif_details.get("Software"),
            })
        elif make_tag or exif_details.get("Model"):
            findings.append({
                "code": "CAMERA_HARDWARE_METADATA",
                "severity": "informational",
                "title": "Camera Hardware Signature Present",
                "description": f"Image contains camera hardware tags ({exif_details.get('Make', '')} {exif_details.get('Model', '')}). Note that metadata can be copied or injected.",
                "origin_proof": False,
                "evidence": f"{exif_details.get('Make', '')} {exif_details.get('Model', '')}",
            })
    else:
        findings.append({
            "code": "MISSING_EXIF",
            "severity": "informational",
            "title": "No EXIF Metadata Present",
            "description": "Image contains no embedded EXIF tags. This is neutral: social media platforms and messaging apps strip EXIF automatically, and AI generators also omit EXIF.",
            "origin_proof": False,
            "evidence": "0 EXIF tags discovered",
        })

    # 2. Container and ICC Profile
    icc_profile = pil_img.info.get("icc_profile")
    has_icc = icc_profile is not None
    if not has_icc:
        findings.append({
            "code": "MISSING_ICC_PROFILE",
            "severity": "informational",
            "title": "Standard or Missing Color Profile",
            "description": "No distinct ICC color management profile embedded. Typical for web-optimized, resaved, or synthetic images.",
            "origin_proof": False,
            "evidence": "None",
        })

    # 3. Dimensions & Aspect Ratio Analysis
    aspect_ratio = width / height if height > 0 else 1.0
    is_square = abs(aspect_ratio - 1.0) < 0.01

    if is_square and (width == 1024 or width == 512 or width == 256):
        findings.append({
            "code": "GENERATOR_CANONICAL_DIMENSIONS",
            "severity": "low",
            "title": "Canonical Synthetic Aspect & Resolution",
            "description": f"Image dimension {width}x{height} matches the native output format of popular GAN/Diffusion architectures (e.g., StyleGAN2 1024x1024). This is an indicator for review, not proof.",
            "origin_proof": False,
            "evidence": f"{width}x{height} (1:1 ratio)",
        })

    # 4. JPEG Compression & Quantization
    quantization_tables = getattr(pil_img, "quantization", None)
    if img_format.upper() in ["JPEG", "JPG"] and quantization_tables:
        findings.append({
            "code": "JPEG_QUANTIZATION_PRESENT",
            "severity": "informational",
            "title": "Discrete Cosine Transform (DCT) Quantization Present",
            "description": f"Standard JPEG lossy compression tables found ({len(quantization_tables)} tables active). Resaving alter frequency coefficients.",
            "origin_proof": False,
            "evidence": f"{len(quantization_tables)} quantization matrices",
        })

    # 5. Frequency & Noise Characteristics (Laplacian Variance)
    laplacian = cv2.Laplacian(gray_array, cv2.CV_64F)
    laplacian_var = float(laplacian.var())

    if laplacian_var < 50.0:
        findings.append({
            "code": "LOW_TEXTURE_VARIANCE",
            "severity": "low",
            "title": "Atypical Smoothness or Heavy Filtering",
            "description": f"Low Laplacian texture variance ({laplacian_var:.1f}). May indicate unnatural synthetic skin smoothing, heavy noise reduction, or out-of-focus capture.",
            "origin_proof": False,
            "evidence": f"Variance: {laplacian_var:.1f}",
        })
    elif laplacian_var > 1500.0:
        findings.append({
            "code": "HIGH_FREQUENCY_VARIANCE",
            "severity": "informational",
            "title": "Elevated High-Frequency Detail",
            "description": f"Strong edge sharpness and micro-texture variance ({laplacian_var:.1f}). Suggests high-resolution capture or synthetic micro-detail rendering.",
            "origin_proof": False,
            "evidence": f"Variance: {laplacian_var:.1f}",
        })

    # 6. Channel Statistics
    mean_r, mean_g, mean_b = img_array.mean(axis=(0, 1))
    std_r, std_g, std_b = img_array.std(axis=(0, 1))

    return {
        "metadata": {
            "format": img_format,
            "width": width,
            "height": height,
            "aspect_ratio": f"{round(aspect_ratio, 2)}:1",
            "color_mode": color_mode,
            "exif_present": exif_present,
            "has_icc_profile": has_icc,
            "laplacian_variance": round(laplacian_var, 2),
            "color_statistics": {
                "mean_rgb": [round(float(mean_r), 1), round(float(mean_g), 1), round(float(mean_b), 1)],
                "std_rgb": [round(float(std_r), 1), round(float(std_g), 1), round(float(std_b), 1)],
            },
        },
        "findings": findings,
        "engine_version": "forensics-v1",
    }
