import io
from PIL import Image
from backend.services.forensics import analyze_image_forensics


def test_analyze_image_forensics_basic():
    img = Image.new("RGB", (1024, 1024), color=(220, 180, 170))
    buf = io.BytesIO()
    img.save(buf, format="JPEG")
    raw_bytes = buf.getvalue()

    res = analyze_image_forensics(raw_bytes)
    assert "metadata" in res
    assert "findings" in res
    assert res["engine_version"] == "forensics-v1"

    meta = res["metadata"]
    assert meta["format"] == "JPEG"
    assert meta["width"] == 1024
    assert meta["height"] == 1024
    assert meta["aspect_ratio"] == "1.0:1"

    # All findings must state origin_proof is False
    for finding in res["findings"]:
        assert finding["origin_proof"] is False
        assert finding["severity"] in ["informational", "low", "medium", "high"]
