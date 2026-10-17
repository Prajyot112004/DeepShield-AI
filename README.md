# DeepShield AI — Deepfake Face Detection & Digital Forensics

> **An explainable, dual-engine image-forensics web application built with HTML, CSS, vanilla JavaScript, FastAPI, and PyTorch.**

DeepShield AI analyzes uploaded face images using two separately reported forensic engines: (1) trained convolutional neural networks, with **XceptionNet as the primary detector** and **ResNet50 as a secondary comparison model**; and (2) metadata and image-artifact heuristics. The application provides Grad-CAM visual explanations, calculates an SHA-256 hash of the original uploaded file, saves analysis history, and generates downloadable PDF forensic reports.

**Project status:** Architecture and implementation specification. Models are already trained; the web application, calibrated scoring, report generation, and verification endpoints are features to implement and validate. Do not treat proposed features as completed until tested.

## Contents

1. [Objectives](#1-objectives)
2. [Technology stack](#2-technology-stack)
3. [Core features](#3-core-features)
4. [System architecture](#4-system-architecture)
5. [End-to-end workflow](#5-end-to-end-workflow)
6. [Project folder structure](#6-project-folder-structure)
7. [Frontend specification](#7-frontend-specification)
8. [Neural inference engine](#8-neural-inference-engine)
9. [Metadata and artifact engine](#9-metadata-and-artifact-engine)
10. [Explainability with Grad-CAM](#10-explainability-with-grad-cam)
11. [SHA-256 integrity and verification ledger](#11-sha-256-integrity-and-verification-ledger)
12. [PDF forensic reports](#12-pdf-forensic-reports)
13. [Database design](#13-database-design)
14. [REST API design](#14-rest-api-design)
15. [Environment setup](#15-environment-setup)
16. [Model integration](#16-model-integration)
17. [Security, privacy, and limitations](#17-security-privacy-and-limitations)
18. [Testing and evaluation](#18-testing-and-evaluation)
19. [Deployment](#19-deployment)
20. [Development roadmap](#20-development-roadmap)
21. [Future enhancements](#21-future-enhancements)
22. [Contributing and license](#22-contributing-and-license)

---

## 1. Objectives

- Provide a convenient browser interface to upload and analyze a face image.
- Use the **best-performing trained XceptionNet** as the default neural detector.
- Show **ResNet50 predictions separately** as a comparison, not as ground truth.
- Identify observable metadata or image-processing indicators without pretending those indicators prove an image is AI-generated.
- Visualize image regions that influence the model with **Grad-CAM**.
- Record SHA-256 digests for **file-integrity verification** and generate reproducible analysis reports.
- Maintain a searchable history of analyses while minimizing retention of sensitive images.
- Separate *model prediction*, *forensic observations*, and *cryptographic integrity* so their meanings remain clear.

**Scope:** Still-image face detection and classification. Video forensics is a potential future extension, not a current capability.

## 2. Technology stack

| Layer | Technology | Purpose |
|---|---|---|
| Frontend | **HTML5** | Semantic pages and forms |
| Frontend | **CSS3** | Dark glassmorphic theme, responsiveness, transitions |
| Frontend | **Vanilla JavaScript (ES modules)** | Upload interaction, API calls, charts, dynamic result views |
| Backend | **Python 3.11+ / FastAPI** | API routes, file handling, validation, orchestration |
| AI | **PyTorch / torchvision** | Model loading and inference |
| Primary neural model | **XceptionNet** | Main real-vs-fake face prediction |
| Secondary neural model | **ResNet50** | Independent comparison prediction |
| Explainability | **Grad-CAM** | Heatmaps over model-relevant image areas |
| Image processing | **Pillow / OpenCV / NumPy** | Validation, preprocessing, artifact measurements |
| Metadata | **Pillow EXIF / optional ExifTool** | EXIF/XMP/ICC and structural inspection when available |
| Hashing | **Python `hashlib`** | SHA-256 of raw upload bytes |
| Reports | **ReportLab** | PDF report generation |
| Database | **SQLite (development), PostgreSQL (production)** | Analysis results, audit/verification records |
| ORM / migrations | **SQLAlchemy / Alembic** | Persistent database models and schema migrations |
| Hosting | **Uvicorn / reverse proxy** | API and static-site serving |

**Frontend constraint: STRICT.** Use **only HTML, CSS, and plain JavaScript**. Do **not** introduce React, Vue, Angular, Next.js, TypeScript, Tailwind, Bootstrap, jQuery, or Framer Motion. Implement animations using CSS keyframes/transitions and optionally the native Web Animations API. Use CSS/SVG for charts and visual indicators, or an optional lightweight browser chart library only if explicitly approved later.

## 3. Core features

### 3.1 Neural deepfake detection

- Upload a JPG, JPEG, PNG, or WEBP still image (formats subject to server decoding policy).
- Run the image through the checkpoint-compatible preprocessing pipeline.
- Display **XceptionNet** probability and predicted class (Real / Fake / Inconclusive, depending on calibrated threshold policy).
- Optionally run **ResNet50** on the same image and show its result independently.
- Show an **agreement/disagreement** marker when both models are evaluated.
- Explicitly distinguish a model confidence score from guaranteed authenticity.

### 3.2 Metadata and image-artifact analysis

- Inspect image dimensions, format, EXIF tags, software markers, ICC profiles, and codec/container properties.
- Optionally inspect JPEG quantization / compression clues, repeated patterns, frequency characteristics, and other measurable features.
- Present findings with a **description, evidence, limitations, and severity**.
- Treat missing EXIF as **neutral/unknown**, not automatically fake.
- Treat any alleged StyleGAN-related signatures as **hypotheses** to evaluate on labeled validation data; metadata inspection cannot reliably prove an image came from StyleGAN2 or a particular website.

### 3.3 Explainable AI

- Generate a Grad-CAM visualization for XceptionNet and optionally ResNet50.
- Provide side-by-side original image, heatmap, and overlay.
- State clearly: heatmaps indicate model attention/sensitivity, **not localized proof of manipulation**.

### 3.4 Cryptographic verification

- SHA-256 digest of **the exact original uploaded bytes**, computed before preprocessing.
- Unique report ID and UTC creation timestamp.
- Immutable-in-application record policy or append-only audit trail for verification events.
- An endpoint to submit a file again and compare its hash with a stored report.
- PDF report includes the full digest and model/version identifiers.
- Never label a SHA-256 match as proof of realness. It establishes only that the bytes match the recorded file.

### 3.5 History and reporting

- Analysis dashboard with latest scans and filterable records.
- Result detail with separate neural, artifact, and integrity sections.
- Download PDF report for any retained analysis record.
- Option to delete stored image and analysis record, subject to clearly disclosed retention rules.

## 4. System architecture

```mermaid
flowchart TD
    A[Browser: HTML + CSS + Vanilla JavaScript] -->|HTTPS multipart upload| B[FastAPI API]
    B --> C[File validation and byte hashing]
    C --> D[Image decode and checkpoint-compatible preprocessing]
    D --> E[XceptionNet primary]
    D --> F[ResNet50 comparison]
    C --> G[Metadata and artifact heuristics]
    E --> H[Grad-CAM generator]
    F --> H
    E --> I[Analysis result aggregator]
    F --> I
    G --> I
    H --> I
    C --> I
    I --> J[(SQLite / PostgreSQL)]
    I --> K[ReportLab PDF generator]
    J --> K
    I -->|JSON response| A
    K -->|Downloadable PDF| A
    A -->|File plus report ID| L[Integrity verification API]
    L --> J
```

**Architectural rule:** Present the neural predictions and forensic findings as separate outputs. A single blended “certainty” score should only be added after defining and validating a sound fusion/calibration method on held-out data.

## 5. End-to-end workflow

1. The user opens the responsive upload page.
2. JavaScript supports drag-and-drop, browse, previews, and basic client-side checks.
3. The browser sends the original file to `POST /api/v1/analyses` as `multipart/form-data`.
4. FastAPI enforces size limits and validates the actual file content, not just its extension or MIME label.
5. FastAPI computes SHA-256 from the original byte stream.
6. The image is decoded safely and transformed according to **each model's original training configuration**.
7. XceptionNet performs primary inference; ResNet50 optionally performs comparison inference.
8. The forensic engine independently extracts metadata and runs applicable heuristics.
9. Grad-CAM produces an optional visualization using an appropriate final convolutional feature layer.
10. The system stores metadata, model versions, outputs, hash, timestamps, and report ID in the database.
11. The API returns separate result sections to the browser.
12. The user can inspect the results, view available explanations, or download a PDF.
13. Later, the original file can be resubmitted against the report ID to verify that its SHA-256 matches the recorded hash.

## 6. Project folder structure

```text
Deepfake Detection v1/
├── README.md
├── .gitignore
├── .env.example
├── requirements.txt
├── frontend/
│   ├── index.html                 # Home / upload entry point
│   ├── analyze.html               # Upload, preview, progress
│   ├── results.html               # Prediction, forensic and Grad-CAM results
│   ├── history.html               # Previous analyses
│   ├── verify.html                # SHA-256 report verification
│   ├── about.html                 # Methodology and limitations
│   ├── css/
│   │   ├── variables.css
│   │   ├── base.css
│   │   ├── components.css
│   │   ├── animations.css
│   │   └── responsive.css
│   ├── js/
│   │   ├── api.js                 # Fetch requests and error handling
│   │   ├── upload.js              # Drop zone, preview, form controls
│   │   ├── results.js             # Render analysis JSON
│   │   ├── history.js             # Pagination and filters
│   │   ├── verify.js              # Verify form
│   │   ├── theme.js               # Optional theme preferences
│   │   └── utils.js
│   └── assets/
│       ├── icons/
│       └── images/
├── backend/
│   ├── __init__.py
│   ├── main.py                    # FastAPI app / optional static serving
│   ├── api/
│   │   ├── routes_analysis.py
│   │   ├── routes_reports.py
│   │   ├── routes_verification.py
│   │   └── routes_history.py
│   ├── core/
│   │   ├── config.py
│   │   ├── security.py
│   │   └── logging.py
│   ├── models/
│   │   ├── xception_loader.py
│   │   ├── resnet_loader.py
│   │   ├── preprocessing.py
│   │   └── checkpoints/
│   │       ├── xception_best.pth   # Local/private; not committed by default
│   │       └── resnet50_best.pth   # Local/private; not committed by default
│   ├── services/
│   │   ├── inference.py
│   │   ├── forensics.py
│   │   ├── gradcam.py
│   │   ├── hashing.py
│   │   ├── report_service.py
│   │   └── storage.py
│   ├── db/
│   │   ├── session.py
│   │   ├── tables.py
│   │   └── repositories.py
│   ├── schemas/
│   │   ├── analysis.py
│   │   └── verification.py
│   └── templates/
│       └── report_layout.py
├── migrations/                    # Alembic migrations
├── tests/
│   ├── test_api.py
│   ├── test_preprocessing.py
│   ├── test_inference.py
│   ├── test_forensics.py
│   ├── test_hashing.py
│   └── test_reports.py
└── scripts/
    ├── evaluate_models.py
    └── validate_checkpoints.py
```

This structure is a **recommended target repository**, not a claim that all listed files already exist.

## 7. Frontend specification

### 7.1 Design direction

Create a modern glassmorphic dark interface using **HTML5, CSS3 and vanilla JS only**:

- Deep charcoal/navy background with subtle violet/cyan gradients.
- Semi-transparent panels using `backdrop-filter: blur(...)` with solid-color fallback.
- Soft borders, mild shadows, clear hover/focus states.
- CSS keyframe entrance animations and animated progress states.
- Responsive navigation and stacked layouts for mobile.
- Accessible labels, semantic buttons, keyboard-operable drop zone, reduced-motion support.
- Consistent error, empty, loading, and success states.

### 7.2 Pages

| Page | Key UI elements |
|---|---|
| **Home** | Hero section, trust/limitations note, CTA, three-engine overview, recent scan summary |
| **Analyze** | Drag-and-drop zone, file preview, size/type hints, Xception/ResNet toggles, scan action |
| **Results** | Primary classification, model comparison, metadata findings, Grad-CAM gallery, SHA-256 digest, report link |
| **History** | Saved analyses, date/status filters, view/download/delete |
| **Verify** | Original file upload + report ID, digest comparison, match/mismatch details |
| **About / Methodology** | Architecture, model limitations, privacy and hash-verification explanation |

### 7.3 Browser behavior

- Dragover highlights upload zone; dropping files sets the selected image.
- Display preview with `URL.createObjectURL(file)` and revoke object URLs when no longer needed.
- Check permitted size/types in JavaScript for usability, then **revalidate on server**.
- Submit uploads using native `fetch` and `FormData`.
- Show progressive UI stages (uploading, analyzing, generating visuals, ready); do not fabricate exact progress percentages for server-side computation.
- Render server-supplied strings with `textContent`, not untrusted `innerHTML`.
- Use a download link to the report endpoint, with auth protection if accounts are added.

Example vanilla JS API call:

```javascript
// frontend/js/api.js
export async function analyzeImage(file, compareWithResnet = true) {
  const form = new FormData();
  form.append("file", file);
  form.append("run_resnet", String(compareWithResnet));

  const response = await fetch("/api/v1/analyses", {
    method: "POST",
    body: form,
  });

  if (!response.ok) {
    const error = await response.json().catch(() => ({}));
    throw new Error(error.detail || `Analysis failed (${response.status})`);
  }

  return response.json();
}
```

Example glassmorphism (pure CSS):

```css
:root {
  color-scheme: dark;
  --bg: #090e1d;
  --glass: rgba(255, 255, 255, 0.075);
  --border: rgba(255, 255, 255, 0.16);
  --text: #f3f6ff;
  --accent: #7c90ff;
}

body {
  margin: 0;
  background: radial-gradient(circle at 80% 10%, #222d5a 0, transparent 38%), var(--bg);
  color: var(--text);
  font-family: system-ui, sans-serif;
}

.glass-card {
  background: var(--glass);
  border: 1px solid var(--border);
  border-radius: 18px;
  box-shadow: 0 18px 48px rgba(0, 0, 0, 0.2);
  backdrop-filter: blur(18px);
  -webkit-backdrop-filter: blur(18px);
}

@media (prefers-reduced-motion: reduce) {
  *, *::before, *::after { animation-duration: 0.01ms !important; transition-duration: 0.01ms !important; }
}
```

## 8. Neural inference engine

### 8.1 Model responsibilities

**XceptionNet — primary.** Use the saved best-performing XceptionNet checkpoint for the main prediction. Load the **exact architecture/head, class mapping, transforms, resize/crop policy, normalization, and threshold** used in training.

**ResNet50 — secondary.** Load the existing ResNet50 checkpoint using its own training-time configuration and show its prediction alongside XceptionNet. It is not necessarily an ensemble and need not be run by default when minimizing latency.

### 8.2 Critical checkpoint assumptions

Do **not** assume XceptionNet comes from `torchvision.models`; its implementation may originate from `timm`, a custom module, or another package. The training code determines the correct loader. Avoid changing a classifier head or input preprocessing simply to make a weight file load.

Document the following for **each** checkpoint before deployment:

| Field | Example / action |
|---|---|
| Source architecture | Exact library, code version and constructor |
| Checkpoint file | `xception_best.pth` or actual path |
| Input dimensions | Copy from training configuration; do not guess |
| RGB / BGR | Copy training preprocessing |
| Normalization mean/std | Copy training preprocessing |
| Label order | e.g., `{0: real, 1: fake}` **only if confirmed** |
| Output head | 1-logit sigmoid or 2-logit softmax, according to training |
| Threshold | Tuned/calibrated from held-out validation data |
| Validation metrics | Insert recorded accuracy, precision, recall, F1, AUROC, etc. |
| Model hash/version | SHA-256 of deployed checkpoint + named version |

Inference must use `model.eval()` and `torch.inference_mode()`. Convert model logits to probabilities **according to the head actually used at training**. Use calibrated thresholds; label ambiguous cases *Inconclusive* if validated. Never assign an arbitrary 95% confidence score to every prediction.

### 8.3 Suggested result presentation

```text
Primary detector: XceptionNet
Prediction: Fake
Estimated probability of Fake: [from model]
Threshold: [validated threshold]
Secondary detector: ResNet50
Prediction: [from model]
Model agreement: [Agree / Disagree / Not run]
```

All values must come from genuine inference, never be hard-coded into the UI.

### 8.4 Evaluation before publishing results

Evaluate both models on an independent, leakage-free test set. Report confusion matrix, classwise precision/recall/F1, AUROC (if appropriate), false-positive rate, and calibration. Test behavior under JPEG recompression, resizing, screenshots, images from new generators, and out-of-distribution real portraits. Dataset-specific accuracy does not establish general deepfake detection performance.

## 9. Metadata and artifact engine

The forensic engine is **independent** of the CNN predictions and should output an evidence list rather than an authoritative “AI-origin proof.”

| Signal | What can be observed | Caution |
|---|---|---|
| EXIF data | Camera/software fields, dates, exposure | Legitimate platforms often strip EXIF |
| Image format/container | JPEG, PNG, WEBP, embedded profile | Format is not an origin label |
| Dimensions | Width, height, aspect ratio | Square/standard sizes are common in real images too |
| Compression characteristics | JPEG quantization, double-compression hints | Resaving and social sharing alter compression |
| Frequency/noise patterns | FFT or pixel-noise statistics | Weak signals without validated baselines |
| Color/channel statistics | Histograms, unusual artifacts | Sensitive to editing and image content |
| Watermark/provenance fields | Present or missing credentials and software tags | Absence of provenance does not mean fake |

**StyleGAN2 / `thispersondoesnotexist.com`:** A generated image that has been downloaded, edited, resaved, or screenshot may retain no reliable identifying metadata. There is no universally reliable metadata fingerprint that proves StyleGAN2 origin. Use learned visual classification, experimentally validated artifact measures, and any verifiable provenance data when available. Never claim a specific generator based solely on image size or missing EXIF.

Recommended JSON output:

```json
{
  "metadata": {
    "format": "JPEG",
    "width": 1024,
    "height": 1024,
    "exif_present": false
  },
  "findings": [
    {
      "code": "MISSING_EXIF",
      "severity": "informational",
      "description": "No EXIF fields found; this is common in both real and synthetic images.",
      "origin_proof": false
    }
  ],
  "engine_version": "forensics-v1"
}
```

The example is illustrative only.

## 10. Explainability with Grad-CAM

Grad-CAM uses class gradients and intermediate convolutional activations to create a spatial heatmap explaining the CNN output.

**Pipeline:** Select an appropriate final convolutional feature layer → forward pass → backward gradient for target class → compute channel weights → weighted activation map → ReLU → resize to image → overlay.

Display the original image, standalone heatmap, and overlay. Because Xception implementations differ, choose the target layer by inspecting the actual model architecture. Confirm that gradient hooks work in the deployed runtime; ordinary `torch.inference_mode()` should not wrap gradient-based heatmap generation.

**Interpretation disclaimer:** A hot region shows what influenced the model decision, not necessarily a pixel that has been tampered with. Grad-CAM is an explanation aid, not independent forensic proof.

## 11. SHA-256 integrity and verification ledger

### 11.1 Compute hash of original bytes

```python
# backend/services/hashing.py
import hashlib


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()
```

Hash **before decoding, EXIF rotation, crop, resize, or recompression**. A one-byte change produces a different digest. Record the digest in the database together with the analysis ID and UTC timestamp.

### 11.2 Verification process

- Generate a unique analysis/report ID.
- Store: analysis ID, original file SHA-256, model versions, report issue time, and report revision.
- Verification: user uploads original file and supplies report ID → server recalculates SHA-256 → compares digests with constant-time comparison (`hmac.compare_digest`) → returns `match: true` or `false`.
- Optionally record verification attempts in an append-only audit event table.

**Integrity vs authenticity:** Matching SHA-256 verifies exact file identity against the trusted stored record, **not** that the photo is real, that the depicted event happened, or that the report itself is independently trustworthy. A mutable database is not a tamper-proof public blockchain. If independently verifiable reports are required, add a digital signature over a canonical report manifest with a properly managed private key and public-key verification procedure.

## 12. PDF forensic reports

Use ReportLab to generate a clean multi-page report containing:

1. Report ID, date/time in UTC, status, and analysis method.
2. Filename (sanitized), size, dimensions, detected format.
3. XceptionNet classification and probability, threshold, model version.
4. Optional ResNet50 result and agreement status.
5. Key forensic observations with caveats and severity.
6. Grad-CAM overlays, if generated, clearly labeled as explanatory.
7. SHA-256 digest of the uploaded original file.
8. Verification URL/QR code referencing report ID, if implemented.
9. Scope, limitations, model/dataset notes, and disclaimer.

**Suggested report title:** *DeepShield AI — Digital Image Forensic Analysis Report*.

**Important:** Call this an *analysis report* or *file integrity certificate*, not a legal certification that a face is real or that an image is authentic. The PDF is generated by the application and is not inherently independently signed.

## 13. Database design

Start with SQLite locally; set `DATABASE_URL` to PostgreSQL for shared or production environments. Manage changes with Alembic migrations.

### `analyses`

| Column | Type / meaning |
|---|---|
| `id` | UUID primary key |
| `created_at` | UTC timestamp |
| `original_filename` | Sanitized display name |
| `sha256` | 64-character hex digest |
| `file_size_bytes` | Original file size |
| `mime_type` | Validated media type |
| `width`, `height` | Decoded dimensions |
| `primary_model` | XceptionNet checkpoint version |
| `primary_prediction` | Real/Fake/Inconclusive |
| `primary_fake_probability` | Nullable numeric |
| `secondary_model` | ResNet50 checkpoint version or null |
| `secondary_prediction` | Result or null |
| `secondary_fake_probability` | Nullable numeric |
| `forensic_engine_version` | Heuristic implementation version |
| `forensic_findings_json` | Structured findings |
| `gradcam_storage_key` | Nullable private file reference |
| `report_storage_key` | Nullable private file reference |
| `processing_status` | Pending/Completed/Failed |

### `verification_events`

| Column | Type / meaning |
|---|---|
| `id` | UUID primary key |
| `analysis_id` | Reference to analysis |
| `checked_at` | UTC timestamp |
| `submitted_sha256` | Digest of verification upload |
| `matched` | Boolean |

### Optional `users`

Add users, role-based access, sessions, and per-user record ownership if login/account functionality is introduced. Do not expose all users' images/results through unprotected record IDs. Define retention and deletion policy before release.

## 14. REST API design

**Base path:** `/api/v1`

| Method | Route | Purpose |
|---|---|---|
| `GET` | `/health` | Application health |
| `POST` | `/analyses` | Upload and run analysis |
| `GET` | `/analyses` | Paginated analysis history (authorized scope) |
| `GET` | `/analyses/{id}` | Retrieve analysis results |
| `GET` | `/analyses/{id}/gradcam` | Retrieve generated explanatory image |
| `GET` | `/analyses/{id}/report` | Download PDF |
| `DELETE` | `/analyses/{id}` | Delete authorized stored record/data |
| `POST` | `/verifications` | Upload file and compare its hash with report ID |

### `POST /api/v1/analyses`

**Content type:** `multipart/form-data`

| Field | Type | Description |
|---|---|---|
| `file` | File | Required image |
| `run_resnet` | Boolean | Optional; default `true` for model comparison |
| `generate_gradcam` | Boolean | Optional; default `true` |

**Illustrative response shape** (numbers are placeholders, not claimed evaluation results):

```json
{
  "analysis_id": "replace-with-server-generated-uuid",
  "status": "completed",
  "created_at": "2026-10-17T14:00:00Z",
  "file": {
    "name": "sample.jpg",
    "sha256": "<64-character-sha256-digest>",
    "width": 1024,
    "height": 1024
  },
  "neural": {
    "primary": {
      "model": "xception",
      "version": "checkpoint-version-here",
      "prediction": "fake",
      "fake_probability": 0.91,
      "threshold": 0.5
    },
    "secondary": {
      "model": "resnet50",
      "version": "checkpoint-version-here",
      "prediction": "fake",
      "fake_probability": 0.82,
      "threshold": 0.5
    },
    "agreement": true
  },
  "forensics": {
    "engine_version": "forensics-v1",
    "findings": []
  },
  "gradcam_url": "/api/v1/analyses/replace-with-server-generated-uuid/gradcam",
  "report_url": "/api/v1/analyses/replace-with-server-generated-uuid/report"
}
```

`0.91`, `0.82`, and `0.5` are **schema examples only**; use checkpoint output and validated thresholds in the real system.

### `POST /api/v1/verifications`

Accept `multipart/form-data`: `analysis_id` + `file`. Response:

```json
{
  "analysis_id": "replace-with-server-generated-uuid",
  "matched": true,
  "verification": "Original file bytes match the SHA-256 stored for this report.",
  "authenticity_proven": false
}
```

### Error policy

- `400`: malformed parameters.
- `413`: image exceeds configured size limit.
- `415`: unsupported actual image format.
- `422`: invalid or undecodable image / validation error.
- `404`: record absent or inaccessible.
- `429`: request quota exceeded.
- `500`: internal failure; avoid leaking file paths, secrets, and stack traces.

For slow inference or heavy concurrency, change uploads to an async-job architecture (`202 Accepted`, polling endpoint and job queue). Do not block a production web worker indefinitely.

## 15. Environment setup

> These commands are an **implementation guide**. The README alone does not create the listed application source files; implement the target folder structure first.

### 15.1 Requirements

- Python **3.11+** with a PyTorch build compatible with your Python version and hardware.
- Modern web browser supporting ES modules, `fetch`, and CSS `backdrop-filter` (fallback supported).
- Model `.pth` checkpoints and original training preprocessing details.
- Sufficient RAM/VRAM for the selected networks; CPU inference may be slower.

### 15.2 Clone and create an environment

```bash
git clone https://github.com/<your-username>/DeepShield-AI.git
cd DeepShield-AI
python -m venv .venv
```

**Windows PowerShell:**

```powershell
.\.venv\Scripts\Activate.ps1
```

**Linux/macOS:**

```bash
source .venv/bin/activate
```

### 15.3 Dependencies

Install a **hardware-appropriate** PyTorch build using official PyTorch installation instructions. Then install the remaining dependencies from `requirements.txt`:

```text
fastapi
uvicorn[standard]
python-multipart
pydantic-settings
sqlalchemy
alembic
pillow
opencv-python-headless
numpy
reportlab
python-dotenv
# xception architecture package: add the EXACT package/version used in training
# torch / torchvision: pin versions compatible with checkpoint and environment
# psycopg[binary]: add for PostgreSQL deployment
# pytest / httpx: add for tests
```

```bash
pip install -r requirements.txt
```

For reproducible deployment, pin tested versions in your actual `requirements.txt`/lockfile and document checkpoint dependencies.

### 15.4 Environment file

```dotenv
# .env.example
APP_ENV=development
DATABASE_URL=sqlite:///./deepshield.db
MAX_UPLOAD_MB=10
XCEPTION_CHECKPOINT=backend/models/checkpoints/xception_best.pth
RESNET50_CHECKPOINT=backend/models/checkpoints/resnet50_best.pth
DEVICE=auto
STORAGE_DIR=./storage
RETAIN_ORIGINAL_UPLOADS=false
REPORT_BASE_URL=http://127.0.0.1:8000
```

```bash
cp .env.example .env
```

On Windows PowerShell use `Copy-Item .env.example .env`.

**Never commit** `.env`, personal image uploads, database credentials, or unlicensed/private checkpoints to Git.

### 15.5 Start the backend

Once `backend/main.py` has been implemented:

```bash
uvicorn backend.main:app --reload --host 127.0.0.1 --port 8000
```

- API docs: `http://127.0.0.1:8000/docs`
- Health endpoint: `http://127.0.0.1:8000/api/v1/health`

### 15.6 Serve frontend

For development, choose one of two options:

**Option A: FastAPI serves the static frontend** at `/` (recommended for simple deployment). Configure `StaticFiles` and routes for HTML pages, keeping `/api/v1/*` for the API.

**Option B: separate local static server**:

```bash
cd frontend
python -m http.server 5500
```

Then open `http://127.0.0.1:5500`. If using a separate port, change frontend `fetch` URLs to the API origin and configure FastAPI CORS for **that explicit origin**. Do not enable wildcard origins together with credentials in production.

## 16. Model integration

Because your models are already trained, **do not retrain merely to integrate the website**.

1. Export/save the best **XceptionNet** checkpoint and its model-construction code.
2. Export/save **ResNet50** checkpoint and its associated configuration.
3. Confirm whether files contain `state_dict`, a nested checkpoint object, or a serialized model.
4. Match exact key names and classification head output dimensions.
5. Match class mapping, preprocessing, and thresholds to training.
6. Validate with several known real and fake inputs; compare output with the training notebook.
7. Cache model instances in application startup/lifespan instead of loading from disk per request.
8. Default to safe checkpoint-loading practices; only load checkpoints from trusted sources, using `weights_only=True` where compatible with the checkpoint structure.
9. Store model and preprocess version identifiers with every analysis.

**Checkpoint integration checklist**

- [ ] Exact Xception implementation identified
- [ ] Exact ResNet50 head matched
- [ ] Mean/std and image dimensions confirmed
- [ ] Class order confirmed (`real` vs `fake`)
- [ ] Sigmoid/softmax handling confirmed
- [ ] Validation thresholds documented
- [ ] CPU and GPU paths tested
- [ ] Grad-CAM target layers confirmed
- [ ] Model versions/digests recorded

## 17. Security, privacy, and limitations

### Security measures

- Validate image **magic bytes / decoder output**, enforce upload-size and maximum-pixel limits, and guard against decompression bombs.
- Limit parsing resources; reject corrupted content gracefully; scan libraries/dependencies for vulnerabilities.
- Use generated storage names, not user filenames, as filesystem paths.
- Reject path traversal, unsafe SVG/HTML masquerading as images, and arbitrary file uploads.
- Restrict file accessibility by account/owner if user accounts are enabled.
- Add rate limits, per-user quotas, strict CORS, secure headers, and HTTPS in deployment.
- Sanitize filename text and PDF strings; never render untrusted metadata as HTML.
- Avoid leaking originals, full EXIF GPS data, raw file paths, or other sensitive metadata in public logs.
- Use parameterized SQL via the ORM, secure secrets management, and explicit data deletion policies.
- Prefer no original-image retention by default; if stored, encrypt/access-control it and disclose TTL.

### What the application **cannot** prove

- CNN output is a **probabilistic classification** influenced by the training dataset and preprocessing.
- Deepfake detectors can fail on images from unseen generators, compression, screenshots, face editing, and domain shifts.
- Metadata can be missing, fabricated, or stripped from both authentic and synthetic images.
- Grad-CAM is explanatory visualization, not a mathematically conclusive tampering map.
- SHA-256 only verifies a byte-for-byte match against a reference record.
- A generated PDF is not an independently trusted legal or chain-of-custody certificate unless additional verified operational/legal controls and signatures exist.

**User-facing notice:** “Results are algorithmic indicators for review, not definitive proof that an image is real or fake. Preserve original files and seek qualified forensic review for consequential decisions.”

## 18. Testing and evaluation

### Automated tests

- Hash known byte sequences and confirm stable SHA-256 output.
- Confirm changing one byte causes verification mismatch.
- Test allowed/denied formats, corrupted images, excessive file sizes and pixel dimensions.
- Confirm model outputs match the original notebook for fixed images.
- Confirm class indices and score conversions.
- Test metadata: EXIF-rich real photos, EXIF-stripped real photos, synthetic images, edited/recompressed images.
- Verify Grad-CAM image dimensions and absence of NaN/invalid outputs.
- Check report includes correct ID, timestamps, full digest and model versions.
- Test history pagination, authorization, and record deletion.
- Check keyboard support and reduced-motion behavior in frontend.

### Model evaluation to publish

| Metric | XceptionNet | ResNet50 |
|---|---|---|
| Accuracy | *Enter measured result* | *Enter measured result* |
| Precision | *Enter measured result* | *Enter measured result* |
| Recall | *Enter measured result* | *Enter measured result* |
| F1-score | *Enter measured result* | *Enter measured result* |
| AUROC | *Enter measured result* | *Enter measured result* |
| False-positive rate | *Enter measured result* | *Enter measured result* |
| Test-set size | *Enter measured result* | *Enter measured result* |

Do not invent accuracy values. Report dataset identity, train/validation/test split, leakage controls, preprocessing, checkpoint versions, and in-distribution vs out-of-distribution performance.

## 19. Deployment

### Small demo deployment

- Serve vanilla HTML/CSS/JS as static files from FastAPI or a static server.
- Run Uvicorn behind a reverse proxy with HTTPS.
- Cache model weights at startup and size worker count to available RAM/VRAM.
- Use SQLite for single-instance development/demos; migrate to PostgreSQL for shared production usage.
- Store report files in private disk/object storage with deletion/expiry policies.

### Production-readiness checklist

- [ ] HTTPS and reverse proxy configured
- [ ] Tested PyTorch build and checkpoint dependencies pinned
- [ ] CORS and allowed-host policy locked down
- [ ] Authentication/authorization added if history is shared
- [ ] Resource, upload and request limits enforced
- [ ] Data retention and privacy notice published
- [ ] Health and structured error logging in place
- [ ] Database migrations/backups configured
- [ ] Model version and evaluation documentation available
- [ ] Report/signature policy clearly described

## 20. Development roadmap

| Phase | Deliverables |
|---|---|
| **1. Foundation** | Initialize FastAPI API, SQLAlchemy, static HTML/CSS/JS pages, configuration |
| **2. Neural inference** | Load existing XceptionNet/ResNet50 checkpoints; verify training consistency |
| **3. Upload experience** | Drag/drop, previews, API integration, errors/loading, responsive glass UI |
| **4. Forensics** | EXIF/format inspection, artifact findings with caveats, structured JSON |
| **5. Explainability** | Grad-CAM generation and image gallery |
| **6. Integrity/reporting** | SHA-256, stored ledger records, ReportLab PDF, file re-verification |
| **7. History** | Persistent records, filters, detail view, deletion, privacy controls |
| **8. Hardening** | Testing, evaluation, rate limits, access controls, deployment |

## 21. Future enhancements

- Short-video support with sampled frames, temporal consistency checks, and explicit limitations.
- Batch-processing for authorized datasets.
- Optional support for verifiable C2PA provenance manifests, with clear distinction between present, valid, absent, and invalid manifests.
- Improved cross-generator robustness and out-of-distribution evaluation.
- Optional calibration/ensemble strategies validated on an independent dataset.
- Signed report manifests and independently verifiable signatures.
- Admin monitoring, scan quotas, and retention dashboard.
- Accessibility and localization improvements.

## 22. Contributing and license

Contributions can focus on frontend accessibility, checkpoint reproducibility, forensic benchmark quality, tests, and privacy/security improvements. Open an issue before major architecture changes.

**License:** Choose a license appropriate to the repository, trained-model weights, and dataset terms. Do not assume the training dataset or pretrained model weights may be redistributed; check their respective licenses and permissions before publishing.

---

## Recommended minimum viable release

Implement these features first, in order: **(1) vanilla HTML/CSS/JS upload interface → (2) FastAPI XceptionNet inference → (3) ResNet50 comparison → (4) image metadata findings → (5) Grad-CAM → (6) SHA-256, database ledger, PDF → (7) history and verification.**

**Final stack:** **HTML5 + CSS3 + JavaScript (no frontend framework)** · **FastAPI** · **PyTorch** · **XceptionNet + ResNet50** · **Pillow/OpenCV** · **Grad-CAM** · **SHA-256** · **ReportLab** · **SQLite/PostgreSQL**.
