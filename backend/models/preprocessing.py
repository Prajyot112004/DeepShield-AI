from typing import Union
import io
from PIL import Image
import torch
from torchvision import transforms as T

IMG_SIZE = 224
IMAGENET_MEAN = [0.485, 0.456, 0.406]
IMAGENET_STD = [0.229, 0.224, 0.225]


def get_eval_transforms() -> T.Compose:
    """
    Evaluation transform pipeline matching the exact training configuration:
    1. Resize to (224, 224)
    2. Convert to PyTorch Tensor [0.0, 1.0]
    3. Normalize with ImageNet mean and standard deviation
    """
    return T.Compose([
        T.Resize((IMG_SIZE, IMG_SIZE)),
        T.ToTensor(),
        T.Normalize(mean=IMAGENET_MEAN, std=IMAGENET_STD),
    ])


_eval_transform = get_eval_transforms()


def preprocess_image(image_input: Union[bytes, Image.Image]) -> torch.Tensor:
    """
    Takes raw image bytes or a PIL Image, converts to RGB,
    applies the evaluation transform, and adds batch dimension.
    Returns: Tensor of shape (1, 3, 224, 224)
    """
    if isinstance(image_input, bytes):
        pil_image = Image.open(io.BytesIO(image_input)).convert("RGB")
    elif isinstance(image_input, Image.Image):
        pil_image = image_input.convert("RGB")
    else:
        raise ValueError("image_input must be bytes or a PIL.Image instance")

    tensor = _eval_transform(pil_image)
    return tensor.unsqueeze(0)  # Shape: (1, 3, 224, 224)
