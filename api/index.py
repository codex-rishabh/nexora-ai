import sys
import os
import json
import traceback
from pathlib import Path

# Resolve root directory and insert into Python path
ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

# Signal serverless execution
if any([
    os.environ.get("VERCEL"),
    os.environ.get("VERCEL_ENV"),
    os.environ.get("AWS_LAMBDA_FUNCTION_NAME"),
    os.environ.get("LAMBDA_TASK_ROOT")
]):
    os.environ["VERCEL"] = "1"
    os.environ.setdefault("DB_TYPE", "sqlite")

startup_error = None
fastapi_app = None

try:
    from backend.main import app as fastapi_app
except Exception as e:
    startup_error = traceback.format_exc()
    print(f"CRITICAL: Failed to import backend.main:\n{startup_error}", file=sys.stderr, flush=True)
    from fastapi import FastAPI
    from fastapi.responses import JSONResponse

    fastapi_app = FastAPI(title="NEXORA AI - Fallback")

    @fastapi_app.api_route("/{full_path:path}", methods=["GET", "POST", "PUT", "DELETE"])
    async def fallback_route(full_path: str):
        return JSONResponse(
            status_code=500,
            content={
                "status": "error",
                "message": "NEXORA AI Backend failed to start up during cold start.",
                "details": startup_error
            }
        )

async def app(scope, receive, send):
    """ASGI application entry point with resilient lifespan and path resolution for Vercel."""
    if scope["type"] == "lifespan":
        while True:
            message = await receive()
            if message["type"] == "lifespan.startup":
                try:
                    await send({"type": "lifespan.startup.complete"})
                except Exception as exc:
                    print(f"Lifespan startup notice: {exc}", file=sys.stderr, flush=True)
                    await send({"type": "lifespan.startup.complete"})
            elif message["type"] == "lifespan.shutdown":
                await send({"type": "lifespan.shutdown.complete"})
                return

    elif scope["type"] == "http":
        # Restore actual requested path if Vercel rewrite forwarded to /api/index
        for name, val in scope.get("headers", []):
            if name.lower() == b"x-forwarded-uri":
                orig_uri = val.decode("utf-8", errors="ignore").split("?")[0]
                if orig_uri and orig_uri != scope.get("path"):
                    scope["path"] = orig_uri
                    scope["raw_path"] = orig_uri.encode("utf-8")
                break

        # If /api/index or /api is requested directly without subpath, map to /api/health
        if scope.get("path") in ("/api/index", "/api/index.py"):
            scope["path"] = "/api/health"
            scope["raw_path"] = b"/api/health"

        try:
            await fastapi_app(scope, receive, send)
        except Exception as exc:
            tb = traceback.format_exc()
            print(f"CRITICAL ASGI HTTP EXCEPTION:\n{tb}", file=sys.stderr, flush=True)
            body = json.dumps({
                "status": "error",
                "message": "Internal Server Error in ASGI handler",
                "details": str(exc),
                "traceback": tb
            }).encode("utf-8")
            await send({
                "type": "http.response.start",
                "status": 500,
                "headers": [
                    (b"content-type", b"application/json"),
                    (b"content-length", str(len(body)).encode("utf-8")),
                    (b"access-control-allow-origin", b"*"),
                ]
            })
            await send({"type": "http.response.body", "body": body, "more_body": False})
    else:
        await fastapi_app(scope, receive, send)
