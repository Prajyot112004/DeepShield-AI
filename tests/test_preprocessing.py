import io
from PIL import Image
import torch
from backend.models.preprocessing import preprocess_image, IMG_SIZE, IMAGENET_MEAN, IMAGENET_STD


def test_preprocess_image_from_bytes():
    img = Image.new("RGB", (300, 400), color=(128, 64, 32))
    buf = io.BytesIO()
    img.save(buf, format="JPEG")
    raw_bytes = buf.getvalue()

    tensor = preprocess_image(raw_bytes)
    assert isinstance(tensor, torch.Tensor)
    assert tensor.shape == (1, 3, IMG_SIZE, IMG_SIZE)
    assert tensor.dtype == torch.float32


def test_preprocess_image_from_pil():
    img = Image.new("RGB", (512, 512), color=(200, 200, 200))
    tensor = preprocess_image(img)
    assert tensor.shape == (1, 3, 224, 224)
