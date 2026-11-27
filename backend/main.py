import time
from datetime import datetime, timezone
from pathlib import Path
from contextlib import asynccontextmanager
from fastapi import FastAPI, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, FileResponse, Response
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.util import get_remote_address
from slowapi.errors import RateLimitExceeded

from core.config import settings
from core.logging_config import logger
from core.database import Base, engine, check_db_connection
from core.exceptions import NexoraException
from backend.routes.conversations import router as conversations_router
from backend.routes.chat import router as chat_router
from backend.routes.documents import router as documents_router
from backend.routes.multimodal import router as multimodal_router
from backend.routes.auth import router as auth_router

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Lifecycle manager for startup and shutdown procedures."""
    logger.info("Initializing NEXORA AI Backend Service...")
    # Initialize database tables
    try:
        from core.config import is_serverless_env
        if not is_serverless_env():
            Base.metadata.create_all(bind=engine)
            logger.info(f"Database schema initialized successfully (Type: {settings.DB_TYPE}).")
        else:
            logger.info("Serverless environment detected; database tables will initialize lazily on demand.")
    except Exception as e:
        logger.error(f"Database initialization error on startup: {e}")
    yield
    logger.info("NEXORA AI Backend Service shutting down.")

def get_safe_remote_address(request: Request) -> str:
    """Safe client IP extractor for Vercel/proxy environments."""
    x_forwarded_for = request.headers.get("x-forwarded-for")
    if x_forwarded_for:
        return x_forwarded_for.split(",")[0].strip()
    x_real_ip = request.headers.get("x-real-ip")
    if x_real_ip:
        return x_real_ip.strip()
    if request.client and request.client.host:
        return request.client.host
    return "127.0.0.1"

# Rate Limiting Configuration
limiter = Limiter(key_func=get_safe_remote_address, default_limits=[f"{settings.RATE_LIMIT_PER_MINUTE}/minute"])

app = FastAPI(
    title=settings.PROJECT_NAME,
    version=settings.VERSION,
    description="Multimodal AI Companion – RAG-Based Intelligent Communication Platform",
    lifespan=lifespan,
    redirect_slashes=False
)
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

# CORS Configuration
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_origin_regex=r"https?://.*",
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Custom Exception Handler
@app.exception_handler(NexoraException)
async def nexora_exception_handler(request: Request, exc: NexoraException):
    logger.warning(f"Handled application exception: {exc.message} (status: {exc.status_code})")
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "success": False,
            "error": exc.message,
            "details": exc.details,
            "timestamp": datetime.now(timezone.utc).isoformat()
        }
    )

@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    logger.error(f"Unhandled exception on {request.method} {request.url.path}: {str(exc)}", exc_info=True)
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={
            "success": False,
            "error": "An internal server error occurred. Please try again later.",
            "timestamp": datetime.now(timezone.utc).isoformat()
        }
    )

PUBLIC_DIR = Path(__file__).resolve().parent.parent / "public"

# Base & Health Endpoints
@app.get("/", tags=["Health"])
async def root(request: Request):
    accept = request.headers.get("accept", "")
    public_index = PUBLIC_DIR / "index.html"
    if "text/html" in accept and public_index.exists():
        return FileResponse(str(public_index))
    return {
        "project": settings.PROJECT_NAME,
        "version": settings.VERSION,
        "status": "online",
        "docs_url": "/docs"
    }

@app.get("/style.css", include_in_schema=False)
async def serve_css():
    css_file = PUBLIC_DIR / "style.css"
    if css_file.exists():
        return FileResponse(str(css_file), media_type="text/css")
    return Response(content="", media_type="text/css")

@app.get("/app.js", include_in_schema=False)
async def serve_js():
    js_file = PUBLIC_DIR / "app.js"
    if js_file.exists():
        return FileResponse(str(js_file), media_type="application/javascript")
    return Response(content="", media_type="application/javascript")

@app.get("/health", tags=["Health"])
@app.get("/api", tags=["Health"])
@app.get("/api/health", tags=["Health"])
@app.get("/api/index", tags=["Health"])
@app.get("/v1/health", tags=["Health"])
@app.get(f"{settings.API_V1_STR}/health", tags=["Health"])
async def health_check():
    """Returns application health and operational status."""
    return {
        "status": "healthy",
        "service": "NEXORA AI Backend",
        "version": settings.VERSION,
        "environment": settings.ENVIRONMENT,
        "timestamp": datetime.now(timezone.utc).isoformat()
    }

@app.get("/db-check", tags=["Health"])
@app.get("/v1/db-check", tags=["Health"])
@app.get(f"{settings.API_V1_STR}/db-check", tags=["Health"])
async def db_health_check():
    """Checks database connectivity and readiness."""
    try:
        db_status = check_db_connection()
        return {
            "status": "healthy",
            "database": db_status,
            "timestamp": datetime.now(timezone.utc).isoformat()
        }
    except Exception as e:
        return JSONResponse(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            content={
                "status": "unhealthy",
                "database": {"status": "disconnected", "error": str(e)},
                "timestamp": datetime.now(timezone.utc).isoformat()
            }
        )

# Mount API Routers (supporting /api, /api/v1, /v1, and root / for seamless Vercel rewrites)
for prefix in ["/api", settings.API_V1_STR, "/v1", ""]:
    app.include_router(auth_router, prefix=prefix)
    app.include_router(conversations_router, prefix=prefix)
    app.include_router(chat_router, prefix=prefix)
    app.include_router(documents_router, prefix=prefix)
    app.include_router(multimodal_router, prefix=prefix)

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "backend.main:app",
        host=settings.BACKEND_HOST,
        port=settings.BACKEND_PORT,
        reload=settings.DEBUG
    )
