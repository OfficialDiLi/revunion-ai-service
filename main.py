from fastapi import FastAPI
from contextlib import asynccontextmanager
import logging

from api.summerize import router_summarize
from api.explain import router_explain
from api.code import router_code
from core.llm_router import router as llm_router
from config import settings

# Configure logging
logging.basicConfig(
    level=logging.INFO, format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Manage application lifecycle."""
    # Startup
    logger.info(f"Starting {settings.service_name} v{settings.version}")
    logger.info(f"Available LLM providers: {len(llm_router.providers)}")

    # Check provider health
    try:
        available_providers = llm_router.get_available_providers()
        logger.info(
            f"Healthy providers: {len(available_providers)}/{len(llm_router.providers)}"
        )
        if not available_providers:
            logger.warning("No healthy LLM providers available!")
    except Exception as e:
        logger.error(f"Failed to check provider health: {e}")
        logger.info("Service will start with degraded functionality")

    yield

    # Shutdown
    logger.info("Shutting down RevUnion AI Service")


# Create FastAPI app with proper configuration
app = FastAPI(
    title=settings.service_name,
    version=settings.version,
    description="Purpose-built AI utility layer for RevUnion",
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url="/redoc",
)

# Include all routers
app.include_router(router_summarize)
app.include_router(router_explain)
app.include_router(router_code)


@app.get("/")
async def read_root():
    """Root endpoint providing service information."""
    return {
        "service": settings.service_name,
        "version": settings.version,
        "status": "operational",
        "endpoints": {
            "summarize": "/ai/summarize",
            "explain": "/ai/explain",
            "code": "/ai/code",
            "docs": "/docs",
            "health": {
                "summarize": "/ai/summarize/health",
                "explain": "/ai/explain/health",
                "code": "/ai/code/health",
            },
        },
    }


@app.get("/health")
async def overall_health():
    """Overall service health check."""
    try:
        # Check all endpoints
        available_providers = llm_router.get_available_providers()
        total_providers = len(llm_router.providers)

        status = {
            "service": settings.service_name,
            "version": settings.version,
            "status": "healthy" if available_providers else "degraded",
            "providers": {
                "available": len(available_providers),
                "total": total_providers,
                "healthy_percentage": (len(available_providers) / total_providers * 100)
                if total_providers > 0
                else 0,
            },
            "endpoints": {
                "summarize": "/ai/summarize",
                "explain": "/ai/explain",
                "code": "/ai/code",
            },
        }

        return status

    except Exception as e:
        logger.error(f"Health check failed: {e}")
        return {
            "service": settings.service_name,
            "version": settings.version,
            "status": "unhealthy",
            "error": str(e),
            "providers": {"available": 0, "total": len(llm_router.providers)},
        }


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        "main:app", host=settings.host, port=settings.port, reload=settings.debug
    )
