import os
from pathlib import Path
from typing import Optional
import torch
import torch.nn as nn
import timm
from backend.core.config import get_settings
from backend.core.logging import logger

_xception_model: Optional[nn.Module] = None
_device: Optional[torch.device] = None


def get_device() -> torch.device:
    global _device
    if _device is None:
        settings = get_settings()
        if settings.DEVICE == "cuda" or (settings.DEVICE == "auto" and torch.cuda.is_available()):
            _device = torch.device("cuda")
        else:
            _device = torch.device("cpu")
    return _device


def get_xception_model() -> nn.Module:
    """
    Loads and caches the best XceptionNet checkpoint for binary deepfake detection.
    Matches the exact training architecture from timm:
      model = timm.create_model('xception', pretrained=True, num_classes=1)
    """
    global _xception_model
    if _xception_model is not None:
        return _xception_model

    settings = get_settings()
    ckpt_path = Path(settings.XCEPTION_CHECKPOINT)
    if not ckpt_path.is_absolute():
        ckpt_path = settings.base_dir / ckpt_path

    if not ckpt_path.exists():
        raise FileNotFoundError(f"XceptionNet checkpoint not found at: {ckpt_path}")

    device = get_device()
    logger.info(f"Loading XceptionNet model on {device} from {ckpt_path}...")

    # timm uses 'legacy_xception' for the original XceptionNet architecture
    try:
        model = timm.create_model("legacy_xception", pretrained=False, num_classes=1)
    except Exception:
        model = timm.create_model("xception", pretrained=False, num_classes=1)

    checkpoint = torch.load(ckpt_path, map_location="cpu", weights_only=True)
    if isinstance(checkpoint, dict) and "state_dict" in checkpoint:
        state_dict = checkpoint["state_dict"]
    elif isinstance(checkpoint, dict):
        state_dict = checkpoint
    else:
        state_dict = checkpoint

    missing, unexpected = model.load_state_dict(state_dict, strict=True)
    if missing or unexpected:
        logger.warning(f"Xception load warning - missing: {len(missing)}, unexpected: {len(unexpected)}")

    model = model.to(device)
    model.eval()

    # Freeze model parameters for inference
    for param in model.parameters():
        param.requires_grad = False

    _xception_model = model
    logger.info("XceptionNet loaded successfully and cached.")
    return _xception_model


def get_xception_target_layer(model: nn.Module) -> nn.Module:
    """
    Returns the final feature conv layer for Grad-CAM explanation.
    In timm's Xception, conv4.pointwise is the final 2048-channel convolutional feature map.
    """
    if hasattr(model, "conv4") and hasattr(model.conv4, "pointwise"):
        return model.conv4.pointwise
    if hasattr(model, "act4"):
        return model.act4
    # Fallback to last conv2d
    convs = [m for m in model.modules() if isinstance(m, nn.Conv2d)]
    if convs:
        return convs[-1]
    raise ValueError("Could not identify convolutional target layer in XceptionNet.")
