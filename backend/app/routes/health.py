from fastapi import APIRouter

from app.core.config import settings

router = APIRouter()


@router.get("/health")
async def health_check() -> dict[str, str]:
    return {
        "status": "healthy",
        "application": settings.app_name,
        "version": settings.version,
    }


@router.get("/api/v1/info")
async def application_info() -> dict[str, str]:
    return {
        "application": settings.app_name,
        "version": settings.version,
        "environment": settings.environment,
    }
