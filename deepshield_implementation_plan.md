# DeepShield AI — Comprehensive Implementation Plan

## Executive Overview
DeepShield AI is an explainable, dual-engine image forensics and deepfake face detection web application. It integrates:
1. **Primary Neural Detector:** Best-performing XceptionNet (via `timm`, binary logit output).
2. **Secondary Comparison Model:** ResNet checkpoint (binary logit output).
3. **Forensic Metadata & Artifact Engine:** EXIF/ICC extraction, JPEG quantization, frequency/noise analysis, and heuristic findings with explicit disclaimers.
4. **Explainable AI (Grad-CAM):** Feature activation heatmaps and overlay visualizations for model interpretation.
5. **Cryptographic Integrity Ledger:** SHA-256 pre-decode byte hashing and constant-time verification against stored report records.
6. **PDF Forensic Report Generation:** ReportLab-generated verifiable analysis certificates.
7. **Pure Vanilla Frontend:** Strictly HTML5 + CSS3 + ES Modules (no frontend frameworks or external CSS libraries), featuring a dark glassmorphic UI.

---

## Technical Audit & Model Findings

During our pre-implementation audit of the training notebooks and checkpoint files in the workspace:

| Specification | Primary Model (XceptionNet) | Secondary Model (ResNet) |
|---|---|---|
| **Checkpoint file** | `best_xception.pth` (83.5 MB) | `Resnet50.pth` (44.8 MB) |
| **Actual Architecture** | `timm.create_model('legacy_xception', num_classes=1)` | `torchvision.models.resnet18` with `fc = Linear(512, 1)` *(Note: File named Resnet50.pth, but weight shapes match ResNet18)* |
| **Weight Verification** | Verified: **0 missing, 0 unexpected keys** | Verified: **0 missing, 0 unexpected keys** |
| **Input Shape** | `(1, 3, 224, 224)` | `(1, 3, 224, 224)` |
| **Normalization** | Mean: `[0.485, 0.456, 0.406]`, Std: `[0.229, 0.224, 0.225]` | Mean: `[0.485, 0.456, 0.406]`, Std: `[0.229, 0.224, 0.225]` |
| **Class Mapping** | `0 = Real`, `1 = Fake` | `0 = Real`, `1 = Fake` |
| **Score Interpretation** | `sigmoid(logit) > 0.5` is **Fake** | `sigmoid(logit) > 0.5` is **Fake** |
| **Grad-CAM Target Layer** | `conv4.pointwise` (Verified: `[1, 2048, 7, 7]`) | `layer4[1].conv2` (Verified: `[1, 512, 7, 7]`) |

---

## Phased Implementation Roadmap

```mermaid
flowchart LR
    P1[Phase 1: Backend Core & DB] --> P2[Phase 2: Inference & Forensics]
    P2 --> P3[Phase 3: Grad-CAM & Reports]
    P3 --> P4[Phase 4: REST API Endpoints]
    P4 --> P5[Phase 5: Glassmorphic Frontend]
    P5 --> P6[Phase 6: Testing & Verification]
```

### Phase 1: Backend Foundation, Database & Core Services
- **Environment & Config:** `backend/core/config.py` using `pydantic-settings` to manage checkpoints, database URLs, max upload size (15MB), storage directories.
- **Security & Validation:** `backend/core/security.py` verifying file headers (magic bytes), mime types (`image/jpeg`, `image/png`, `image/webp`), dimension limits, and filename sanitization.
- **Database Schema:** SQLAlchemy models in `backend/db/tables.py`:
  - `AnalysisRecord`: UUID, creation timestamp, original filename, SHA-256 digest, dimensions, file size, primary and secondary predictions, fake probabilities, forensic findings JSON, Grad-CAM storage key, PDF report storage key.
  - `VerificationEvent`: UUID, `analysis_id`, checked timestamp, submitted SHA-256 digest, match status.
- **Cryptographic Hashing:** `backend/services/hashing.py` computing SHA-256 over raw uploaded byte stream **prior** to any decoding.

### Phase 2: Neural Inference & Forensic Artifact Engine
- **Preprocessing:** `backend/models/preprocessing.py` standardizing inputs to 224x224 RGB tensors with ImageNet normalization.
- **Model Loaders:** Singletons in `backend/models/xception_loader.py` and `resnet_loader.py` that load weights at startup and stay cached in memory.
- **Inference Service:** `backend/services/inference.py` evaluating XceptionNet and optional ResNet with `torch.inference_mode()`, calculating `sigmoid` probabilities, and evaluating model agreement.
- **Forensic Engine:** `backend/services/forensics.py`:
  - EXIF tag parsing and camera/software inspection.
  - ICC profile and color space checks.
  - JPEG compression and quantization table analysis.
  - Frequency / Laplacian noise distribution heuristics.
  - Findings tagged with severity (`informational`, `low`, `medium`, `high`) and disclaimers (`origin_proof: false`).

### Phase 3: Explainability (Grad-CAM) & PDF Forensic Reports
- **Grad-CAM Generator:** `backend/services/gradcam.py` attaching forward/backward hooks to target conv layers, calculating gradients against output logit, producing Jet-colormap heatmaps, and creating side-by-side / overlay visuals.
- **Storage Management:** `backend/services/storage.py` handling file persistence in `storage/gradcam/` and `storage/reports/`.
- **ReportLab PDF Generator:** `backend/services/report_service.py` creating multi-page digital image forensic certificates:
  - Header with Report ID, UTC timestamp, and status.
  - File integrity block with complete SHA-256 digest.
  - Model prediction breakdown, probability gauge, and agreement status.
  - Table of forensic findings with caveats and severity.
  - Embedded Grad-CAM heatmap overlays.
  - Prominent scientific/legal disclaimer stating findings are probabilistic indicators.

### Phase 4: REST API Implementation
- `POST /api/v1/analyses`: Multipart upload (`file`, `run_resnet`, `generate_gradcam`).
- `GET /api/v1/analyses`: Paginated history with status and date filters.
- `GET /api/v1/analyses/{id}`: Detailed analysis results.
- `GET /api/v1/analyses/{id}/gradcam`: Grad-CAM visualization image.
- `GET /api/v1/analyses/{id}/report`: Downloadable PDF report.
- `DELETE /api/v1/analyses/{id}`: Record and asset deletion.
- `POST /api/v1/verifications`: Multipart upload (`analysis_id` + `file`) with constant-time SHA-256 comparison (`hmac.compare_digest`).
- `GET /api/v1/health`: Model health, GPU/CPU status, database readiness.

### Phase 5: Pure Vanilla Glassmorphic Frontend
*Strictly Vanilla HTML5, CSS3, ES Modules without external UI frameworks.*
- **CSS Architecture:**
  - `variables.css`: Theme tokens (deep navy background `#090e1d`, frosted glass card `rgba(255, 255, 255, 0.075)`, neon cyan/violet accents, typography).
  - `base.css`: Reset, modern typography, layout containers.
  - `components.css`: Glass cards, progress rings, pill badges, upload dropzone, buttons, data tables, modals.
  - `animations.css`: Keyframe transitions, pulse glows, card entrance motions, reduced-motion fallbacks.
  - `responsive.css`: Mobile and tablet media queries.
- **HTML Pages & JS Modules:**
  1. `index.html`: Hero banner, overview of dual neural + forensic engines, recent analyses summary.
  2. `analyze.html` (`upload.js`): Drag-and-drop zone with instant local preview (`URL.createObjectURL`), model configuration toggles, animated multi-step analysis progress indicator.
  3. `results.html` (`results.js`): Real/Fake probability gauge, Xception vs ResNet agreement card, forensic findings list with severity tags, Grad-CAM interactive viewer (original, heatmap, overlay), SHA-256 copy button, PDF report download CTA.
  4. `history.html` (`history.js`): Filterable scan table with pagination, preview thumbnail, view details, PDF download, and record deletion.
  5. `verify.html` (`verify.js`): Verification form for uploading a suspected file and entering a Report ID to cryptographically verify if bytes match the original scan.
  6. `about.html`: Methodology documentation, explainability primer, and forensic limitations.

### Phase 6: Automated Testing & Verification
- Unit test suite (`tests/`):
  - `test_hashing.py`: Stable SHA-256 verification and 1-byte mismatch detection.
  - `test_preprocessing.py`: Tensor shapes, values, and normalization.
  - `test_inference.py`: Model output ranges, sigmoid calculation, agreement logic.
  - `test_forensics.py`: Metadata extraction on various image formats.
  - `test_reports.py`: PDF generation validation.
  - `test_api.py`: FastAPI endpoints testing via `httpx`.
- Verification of browser UI and responsiveness.

---

## Items Needed / Clarifications From Your Side

1. **Secondary Model Labeling:**
   - The checkpoint is named `Resnet50.pth`, but its internal weight architecture (and training notebook) is `ResNet18` (`512 -> 1`).
   - We will configure the architecture loader for `resnet18` so it loads without error. Should we label it in the UI and report as **"ResNet (Secondary Model)"** / **"ResNet-18 (Comparison Model)"**, or keep the literal name **"ResNet50"**?
2. **Threshold & Inconclusive Zone:**
   - The training notebook uses a strict `0.50` binary threshold (`< 0.50` = Real, `> 0.50` = Fake).
   - Would you like a calibrated inconclusive range (e.g. `0.45` to `0.55` = *Inconclusive*), or the standard `0.50` threshold?
3. **Retention of Uploaded Images:**
   - The README suggests minimizing image storage for privacy. By default, we will store Grad-CAM outputs and PDF reports, and can retain or discard raw uploaded images according to `RETAIN_ORIGINAL_UPLOADS` in `.env` (currently set to `true` for local development).
