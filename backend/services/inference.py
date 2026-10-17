from typing import Dict, Any, Optional
import torch
from backend.core.config import get_settings
from backend.models.preprocessing import preprocess_image
from backend.models.xception_loader import get_xception_model, get_device
from backend.models.resnet_loader import get_resnet_model


def classify_probability(
    fake_prob: float,
    threshold: float = 0.50,
    lower_bound: float = 0.45,
    upper_bound: float = 0.55
) -> str:
    """
    Calibrated classification policy:
    - fake_prob >= upper_bound (0.55) -> 'fake'
    - fake_prob <= lower_bound (0.45) -> 'real'
    - between (0.45, 0.55) -> 'inconclusive'
    """
    if fake_prob >= upper_bound:
        return "fake"
    elif fake_prob <= lower_bound:
        return "real"
    else:
        return "inconclusive"


def run_neural_inference(
    image_bytes: bytes,
    run_resnet: bool = True
) -> Dict[str, Any]:
    """
    Runs primary XceptionNet inference and optional ResNet-18 comparison inference.
    Returns structured results with probabilities, predictions, and agreement.
    """
    settings = get_settings()
    device = get_device()
    input_tensor = preprocess_image(image_bytes).to(device)

    # 1. Primary Model: XceptionNet
    xception_model = get_xception_model()
    with torch.inference_mode():
        x_logits = xception_model(input_tensor)
        x_fake_prob = float(torch.sigmoid(x_logits).cpu().item())

    x_pred = classify_probability(
        x_fake_prob,
        threshold=settings.DEFAULT_DECISION_THRESHOLD,
        lower_bound=settings.INCONCLUSIVE_LOWER_THRESHOLD,
        upper_bound=settings.INCONCLUSIVE_UPPER_THRESHOLD,
    )

    primary_result = {
        "model": "XceptionNet",
        "version": "legacy_xception-v1",
        "prediction": x_pred,
        "fake_probability": round(x_fake_prob, 4),
        "real_probability": round(1.0 - x_fake_prob, 4),
        "threshold": settings.DEFAULT_DECISION_THRESHOLD,
        "inconclusive_zone": [settings.INCONCLUSIVE_LOWER_THRESHOLD, settings.INCONCLUSIVE_UPPER_THRESHOLD],
    }

    # 2. Secondary Model: ResNet-18 (optional)
    secondary_result: Optional[Dict[str, Any]] = None
    agreement: Optional[bool] = None

    if run_resnet:
        resnet_model = get_resnet_model()
        with torch.inference_mode():
            r_logits = resnet_model(input_tensor)
            r_fake_prob = float(torch.sigmoid(r_logits).cpu().item())

        r_pred = classify_probability(
            r_fake_prob,
            threshold=settings.DEFAULT_DECISION_THRESHOLD,
            lower_bound=settings.INCONCLUSIVE_LOWER_THRESHOLD,
            upper_bound=settings.INCONCLUSIVE_UPPER_THRESHOLD,
        )

        secondary_result = {
            "model": settings.SECONDARY_MODEL_DISPLAY_NAME,  # ResNet-18
            "version": "resnet18-v1",
            "prediction": r_pred,
            "fake_probability": round(r_fake_prob, 4),
            "real_probability": round(1.0 - r_fake_prob, 4),
            "threshold": settings.DEFAULT_DECISION_THRESHOLD,
            "inconclusive_zone": [settings.INCONCLUSIVE_LOWER_THRESHOLD, settings.INCONCLUSIVE_UPPER_THRESHOLD],
        }

        # Agreement evaluation
        agreement = (x_pred == r_pred)

    return {
        "primary": primary_result,
        "secondary": secondary_result,
        "agreement": agreement,
    }
