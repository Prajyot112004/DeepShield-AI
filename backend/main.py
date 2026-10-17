from contextlib import asynccontextmanager
from pathlib import Path
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
import torch

from backend.core.config import get_settings
from backend.core.logging import logger
from backend.db.session import init_db
from backend.models.xception_loader import get_xception_model, get_device
from backend.models.resnet_loader import get_resnet_model
from backend.api import api_router

settings = get_settings()


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup: Initialize Database
    logger.info("DeepShield AI starting up...")
    init_db()
    logger.info("Database initialized.")

    # Pre-cache neural models
    try:
        logger.info("Pre-warming XceptionNet model...")
        get_xception_model()
        logger.info("Pre-warming ResNet comparison model...")
        get_resnet_model()
        logger.info(f"Models cached successfully on {get_device()}.")
    except Exception as e:
        logger.error(f"Model pre-warming error: {e}")

    yield

    # Shutdown
    logger.info("DeepShield AI shutting down...")


app = FastAPI(
    title="DeepShield AI API",
    description="Explainable Dual-Engine Deepfake Detection & Digital Image Forensics API",
    version="1.0.0",
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url="/redoc",
)

# CORS Middleware
origins = settings.CORS_ORIGINS
if isinstance(origins, str):
    origins = [origins]

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Health check endpoint
@app.get("/api/v1/health", tags=["Health"])
def health_check():
    device = str(get_device())
    cuda_available = torch.cuda.is_available()
    return {
        "status": "healthy",
        "app": settings.APP_NAME,
        "environment": settings.APP_ENV,
        "device": device,
        "cuda_available": cuda_available,
        "primary_model": "XceptionNet",
        "secondary_model": settings.SECONDARY_MODEL_DISPLAY_NAME,
        "storage_ready": settings.storage_path.exists(),
    }


# Include API routes
app.include_router(api_router)

# Mount Static Directories
frontend_dir = settings.base_dir / "frontend"
css_dir = frontend_dir / "css"
js_dir = frontend_dir / "js"
assets_dir = frontend_dir / "assets"
storage_dir = settings.storage_path

if css_dir.exists():
    app.mount("/css", StaticFiles(directory=str(css_dir)), name="css")
if js_dir.exists():
    app.mount("/js", StaticFiles(directory=str(js_dir)), name="js")
if assets_dir.exists():
    app.mount("/assets", StaticFiles(directory=str(assets_dir)), name="assets")
if storage_dir.exists():
    app.mount("/storage", StaticFiles(directory=str(storage_dir)), name="storage")


# Frontend HTML Page Routes
@app.get("/", include_in_schema=False)
def index_page():
    return FileResponse(frontend_dir / "index.html")


@app.get("/index.html", include_in_schema=False)
def index_html_page():
    return FileResponse(frontend_dir / "index.html")


@app.get("/analyze", include_in_schema=False)
@app.get("/analyze.html", include_in_schema=False)
def analyze_page():
    return FileResponse(frontend_dir / "analyze.html")


@app.get("/results", include_in_schema=False)
@app.get("/results.html", include_in_schema=False)
def results_page():
    return FileResponse(frontend_dir / "results.html")


@app.get("/history", include_in_schema=False)
@app.get("/history.html", include_in_schema=False)
def history_page():
    return FileResponse(frontend_dir / "history.html")


@app.get("/verify", include_in_schema=False)
@app.get("/verify.html", include_in_schema=False)
def verify_page():
    return FileResponse(frontend_dir / "verify.html")


@app.get("/about", include_in_schema=False)
@app.get("/about.html", include_in_schema=False)
def about_page():
    return FileResponse(frontend_dir / "about.html")
