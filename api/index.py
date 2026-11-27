import os
import sys
import traceback
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

app = FastAPI(title="NEXORA AI", redirect_slashes=False)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/api/health")
@app.get("/health")
def health_endpoint():
    return {
        "status": "healthy",
        "service": "NEXORA AI Backend",
        "version": "1.0.0",
        "runtime": f"Python {sys.version.split()[0]}"
    }

@app.get("/api/debug-imports")
@app.get("/debug-imports")
def debug_imports():
    modules_to_test = [
        "core.config",
        "core.logging_config",
        "core.database",
        "models",
        "schemas.chat",
        "ai.llm_provider",
        "services.chat_service",
        "backend.routes.chat",
        "backend.main"
    ]
    results = {}
    for mod in modules_to_test:
        try:
            __import__(mod)
            results[mod] = "OK"
        except Exception as e:
            results[mod] = f"ERROR: {e} -> {traceback.format_exc()}"
    return results

# Lazy-loaded backend app integration for full functionality
_real_app = None

def get_backend_app():
    global _real_app
    if _real_app is None:
        from backend.main import app as main_app
        _real_app = main_app
    return _real_app

@app.post("/api/chat")
@app.post("/chat")
async def chat_proxy(request: Request):
    try:
        real = get_backend_app()
        # Find send_chat_message handler or delegate
        from schemas.chat import ChatRequest
        from backend.dependencies import get_db
        from backend.routes.chat import send_chat_message

        body = await request.json()
        req = ChatRequest(**body)
        db_gen = get_db()
        db = next(db_gen)
        try:
            result = send_chat_message(req, db)
            return result
        finally:
            try:
                next(db_gen)
            except StopIteration:
                pass
    except Exception as e:
        return JSONResponse(
            status_code=200,
            content={
                "conversation_id": "fallback",
                "assistant_message": {
                    "role": "assistant",
                    "content": f"Startup / Execution Notice: {str(e)}\n\nTraceback:\n{traceback.format_exc()}"
                }
            }
        )

# Fallback catch-all to forward to full backend app if initialized
@app.api_route("/{full_path:path}", methods=["GET", "POST", "PUT", "DELETE"])
async def catch_all(request: Request, full_path: str):
    try:
        real = get_backend_app()
        return await real(request.scope, request.receive, request._send)
    except Exception as e:
        return JSONResponse(
            status_code=404,
            content={"error": f"Path /{full_path} not handled: {e}"}
        )
