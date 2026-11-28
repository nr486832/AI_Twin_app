from pathlib import Path

from dotenv import load_dotenv

# Load environment variables from backend/.env during local development.
load_dotenv()

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse

from app.core.config import settings
from app.routes.health import router as health_router
from app.routes.conversations import router as conversations_router
from app.routes.ai import router as ai_router
from app.routes.sentiment import router as sentiment_router


BASE_DIR = Path(__file__).resolve().parent
STATIC_DIR = BASE_DIR / "static"
INDEX_FILE = STATIC_DIR / "index.html"

app = FastAPI(
    title=settings.app_name,
    version=settings.version,
    description="Personal AI Twin API",
    docs_url="/docs",
    redoc_url="/redoc",
    openapi_url="/openapi.json",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[settings.frontend_url],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Register API routes before the frontend fallback.
app.include_router(health_router)
app.include_router(conversations_router)
app.include_router(ai_router, prefix="/api/v1")
app.include_router(sentiment_router, prefix="/api/v1")


@app.get("/", include_in_schema=False)
async def serve_frontend():
    """Serve the React application homepage."""
    if not INDEX_FILE.is_file():
        raise HTTPException(
            status_code=503,
            detail="Frontend build is missing. Ensure backend/static/index.html is deployed.",
        )
    return FileResponse(INDEX_FILE)


@app.get("/{full_path:path}", include_in_schema=False)
async def serve_frontend_routes(full_path: str):
    """Serve frontend assets and fall back to index.html for React routes."""
    if not INDEX_FILE.is_file():
        raise HTTPException(
            status_code=503,
            detail="Frontend build is missing. Ensure backend/static/index.html is deployed.",
        )

    # Resolve requested path and prevent traversal outside backend/static.
    requested_file = (STATIC_DIR / full_path).resolve()
    try:
        requested_file.relative_to(STATIC_DIR.resolve())
    except ValueError:
        raise HTTPException(status_code=404, detail="File not found")

    if requested_file.is_file():
        return FileResponse(requested_file)

    # Let the React router handle client-side paths.
    return FileResponse(INDEX_FILE)


@app.on_event("startup")
async def startup_event():
    print("Personal AI Twin application started.")
    print(f"Frontend build available: {INDEX_FILE.is_file()}")


@app.on_event("shutdown")
async def shutdown_event():
    print("Personal AI Twin application shutting down.")