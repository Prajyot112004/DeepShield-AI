"""
Validate deployed model checkpoints and print their architectural configurations,
parameter counts, and SHA-256 integrity digests.
"""
import hashlib
import sys
from pathlib import Path

# Add project root to sys.path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import torch
from backend.core.config import get_settings
from backend.models.xception_loader import get_xception_model
from backend.models.resnet_loader import get_resnet_model


def get_file_sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while chunk := f.read(8192):
            h.update(chunk)
    return h.hexdigest()


def main():
    settings = get_settings()
    print("=" * 60)
    print("DeepShield AI — Model Checkpoint Verification")
    print("=" * 60)

    # 1. XceptionNet Checkpoint
    x_path = Path(settings.XCEPTION_CHECKPOINT)
    if not x_path.is_absolute():
        x_path = settings.base_dir / x_path

    print(f"\n1. Primary Detector: XceptionNet")
    print(f"   Path: {x_path}")
    if x_path.exists():
        size_mb = x_path.stat().st_size / (1024 * 1024)
        digest = get_file_sha256(x_path)
        print(f"   File Size: {size_mb:.2f} MB")
        print(f"   SHA-256: {digest}")
        model_x = get_xception_model()
        params_x = sum(p.numel() for p in model_x.parameters())
        print(f"   Parameters: {params_x:,}")
        print("   Status: VERIFIED & LOADABLE")
    else:
        print("   Status: MISSING")

    # 2. ResNet Checkpoint
    r_path = Path(settings.RESNET50_CHECKPOINT)
    if not r_path.is_absolute():
        r_path = settings.base_dir / r_path

    print(f"\n2. Secondary Detector: {settings.SECONDARY_MODEL_DISPLAY_NAME}")
    print(f"   Path: {r_path}")
    if r_path.exists():
        size_mb = r_path.stat().st_size / (1024 * 1024)
        digest = get_file_sha256(r_path)
        print(f"   File Size: {size_mb:.2f} MB")
        print(f"   SHA-256: {digest}")
        model_r = get_resnet_model()
        params_r = sum(p.numel() for p in model_r.parameters())
        print(f"   Parameters: {params_r:,}")
        print("   Status: VERIFIED & LOADABLE")
    else:
        print("   Status: MISSING")

    print("\n" + "=" * 60)


if __name__ == "__main__":
    main()
