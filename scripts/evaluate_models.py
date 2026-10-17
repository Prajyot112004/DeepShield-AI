"""
Evaluation script to benchmark XceptionNet and ResNet models on a directory of labeled face images.
Usage:
  python scripts/evaluate_models.py --data-dir path/to/dataset --split test
"""
import argparse
import sys
from pathlib import Path

# Add project root to sys.path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from PIL import Image
import torch
from torchvision import transforms as T
from backend.models.xception_loader import get_xception_model, get_device
from backend.models.resnet_loader import get_resnet_model
from backend.models.preprocessing import IMAGENET_MEAN, IMAGENET_STD, IMG_SIZE


def parse_args():
    parser = argparse.ArgumentParser(description="Evaluate DeepShield neural models on test images.")
    parser.add_argument("--data-dir", type=str, required=False, default=None, help="Path to evaluation dataset")
    parser.add_argument("--model", type=str, choices=["xception", "resnet", "both"], default="both")
    return parser.parse_args()


def main():
    args = parse_args()
    print("=" * 60)
    print("DeepShield AI — Model Benchmark Evaluation")
    print("=" * 60)

    if not args.data_dir or not Path(args.data_dir).exists():
        print("Note: No evaluation directory specified or path does not exist.")
        print("To evaluate on a local dataset, run:")
        print("  python scripts/evaluate_models.py --data-dir path/to/real-vs-fake")
        return

    print(f"Data directory: {args.data_dir}")
    # Evaluation routine...


if __name__ == "__main__":
    main()
