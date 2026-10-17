import os
from pathlib import Path
from typing import Optional
import torch
import torch.nn as nn
from torchvision import models
from backend.core.config import get_settings
from backend.core.logging import logger
from .xception_loader import get_device

_resnet_model: Optional[nn.Module] = None


def get_resnet_model() -> nn.Module:
    """
    Loads and caches the secondary comparison ResNet checkpoint.
    Based on the verified training weights in Resnet50.pth, the architecture
    is ResNet-18 with a 512->1 binary logit linear classifier head.
    """
    global _resnet_model
    if _resnet_model is not None:
        return _resnet_model

    settings = get_settings()
    ckpt_path = Path(settings.RESNET50_CHECKPOINT)
    if not ckpt_path.is_absolute():
        ckpt_path = settings.base_dir / ckpt_path

    if not ckpt_path.exists():
        raise FileNotFoundError(f"ResNet checkpoint not found at: {ckpt_path}")

    device = get_device()
    logger.info(f"Loading ResNet comparison model on {device} from {ckpt_path}...")

    model = models.resnet18(weights=None)
    model.fc = nn.Linear(512, 1)

    checkpoint = torch.load(ckpt_path, map_location="cpu", weights_only=True)
    if isinstance(checkpoint, dict) and "state_dict" in checkpoint:
        state_dict = checkpoint["state_dict"]
    elif isinstance(checkpoint, dict):
        state_dict = checkpoint
    else:
        state_dict = checkpoint

    missing, unexpected = model.load_state_dict(state_dict, strict=True)
    if missing or unexpected:
        logger.warning(f"ResNet load warning - missing: {len(missing)}, unexpected: {len(unexpected)}")

    model = model.to(device)
    model.eval()

    for param in model.parameters():
        param.requires_grad = False

    _resnet_model = model
    logger.info("ResNet comparison model loaded successfully and cached.")
    return _resnet_model


def get_resnet_target_layer(model: nn.Module) -> nn.Module:
    """
    Returns the final convolutional feature layer for Grad-CAM in ResNet.
    In ResNet-18, this is layer4[1].conv2 (or the last block in layer4).
    """
    if hasattr(model, "layer4"):
        last_block = model.layer4[-1]
        if hasattr(last_block, "conv2"):
            return last_block.conv2
    convs = [m for m in model.modules() if isinstance(m, nn.Conv2d)]
    if convs:
        return convs[-1]
    raise ValueError("Could not identify convolutional target layer in ResNet.")
