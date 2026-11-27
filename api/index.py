import sys
import traceback
from pathlib import Path

# Add project root to sys.path so modules can be imported inside serverless function
ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

try:
    from backend.main import app
except Exception as e:
    from fastapi import FastAPI
    from fastapi.responses import PlainTextResponse
    tb = traceback.format_exc()
    app = FastAPI(title="NEXORA AI - Fallback")

    @app.api_route("/{full_path:path}", methods=["GET", "POST", "PUT", "DELETE"])
    async def fallback(full_path: str):
        return PlainTextResponse(f"Startup Error:\n{tb}", status_code=500)
