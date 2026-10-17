import io
from PIL import Image
from fastapi.testclient import TestClient
from backend.main import app

client = TestClient(app)


def test_health_endpoint():
    response = client.get("/api/v1/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "healthy"
    assert data["primary_model"] == "XceptionNet"
    assert data["secondary_model"] == "ResNet-18"


def test_full_analysis_and_verification_lifecycle():
    # 1. Create dummy image
    img = Image.new("RGB", (224, 224), color=(140, 120, 100))
    buf = io.BytesIO()
    img.save(buf, format="JPEG")
    image_bytes = buf.getvalue()

    # 2. Upload to POST /api/v1/analyses
    upload_resp = client.post(
        "/api/v1/analyses",
        files={"file": ("test_portrait.jpg", image_bytes, "image/jpeg")},
        data={"run_resnet": "true", "generate_gradcam": "true"},
    )
    assert upload_resp.status_code == 201
    analysis_data = upload_resp.json()
    analysis_id = analysis_data["analysis_id"]

    assert analysis_data["status"] == "completed"
    assert analysis_data["neural"]["primary"]["model"] == "XceptionNet"
    assert analysis_data["neural"]["secondary"]["model"] == "ResNet-18"
    assert len(analysis_data["file"]["sha256"]) == 64
    assert analysis_data["gradcam_url"] is not None

    # 3. Retrieve analysis details via GET /api/v1/analyses/{id}
    detail_resp = client.get(f"/api/v1/analyses/{analysis_id}")
    assert detail_resp.status_code == 200
    assert detail_resp.json()["analysis_id"] == analysis_id

    # 4. Download PDF report via GET /api/v1/analyses/{id}/report
    report_resp = client.get(f"/api/v1/analyses/{analysis_id}/report")
    assert report_resp.status_code == 200
    assert report_resp.headers["content-type"] == "application/pdf"
    assert report_resp.content.startswith(b"%PDF")

    # 5. Check Grad-CAM image via GET /api/v1/analyses/{id}/gradcam
    gradcam_resp = client.get(f"/api/v1/analyses/{analysis_id}/gradcam")
    assert gradcam_resp.status_code == 200
    assert gradcam_resp.headers["content-type"] == "image/png"

    # 6. Verify identical file via POST /api/v1/verifications
    verify_match_resp = client.post(
        "/api/v1/verifications",
        data={"analysis_id": analysis_id},
        files={"file": ("verify_copy.jpg", image_bytes, "image/jpeg")},
    )
    assert verify_match_resp.status_code == 200
    match_data = verify_match_resp.json()
    assert match_data["matched"] is True
    assert match_data["authenticity_proven"] is False

    # 7. Verify mismatched file
    altered_bytes = image_bytes + b"ALTERED_EXTRA_BYTE"
    verify_mismatch_resp = client.post(
        "/api/v1/verifications",
        data={"analysis_id": analysis_id},
        files={"file": ("verify_altered.jpg", altered_bytes, "image/jpeg")},
    )
    assert verify_mismatch_resp.status_code == 200
    assert verify_mismatch_resp.json()["matched"] is False

    # 8. Check History via GET /api/v1/analyses
    history_resp = client.get("/api/v1/analyses")
    assert history_resp.status_code == 200
    history_data = history_resp.json()
    assert history_data["total"] >= 1
    assert any(item["id"] == analysis_id for item in history_data["items"])

    # 9. Clean up via DELETE /api/v1/analyses/{id}
    delete_resp = client.delete(f"/api/v1/analyses/{analysis_id}")
    assert delete_resp.status_code == 200
    assert delete_resp.json()["deleted"] is True
