import io
from PIL import Image
from backend.services.inference import run_neural_inference, classify_probability


def test_classify_probability_policy():
    assert classify_probability(0.85) == "fake"
    assert classify_probability(0.15) == "real"
    assert classify_probability(0.50) == "inconclusive"
    assert classify_probability(0.48) == "inconclusive"
    assert classify_probability(0.53) == "inconclusive"


def test_run_neural_inference_flow():
    img = Image.new("RGB", (224, 224), color=(150, 150, 150))
    buf = io.BytesIO()
    img.save(buf, format="JPEG")
    raw_bytes = buf.getvalue()

    result = run_neural_inference(raw_bytes, run_resnet=True)
    assert "primary" in result
    assert "secondary" in result
    assert "agreement" in result

    primary = result["primary"]
    assert primary["model"] == "XceptionNet"
    assert 0.0 <= primary["fake_probability"] <= 1.0
    assert 0.0 <= primary["real_probability"] <= 1.0
    assert round(primary["fake_probability"] + primary["real_probability"], 2) == 1.0
    assert primary["prediction"] in ["real", "fake", "inconclusive"]

    secondary = result["secondary"]
    assert secondary["model"] == "ResNet-18"
    assert 0.0 <= secondary["fake_probability"] <= 1.0
