import os
import sys
import traceback
from pathlib import Path

# Add project root to sys.path so modules can be imported inside serverless function
ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

real_app = None
startup_error = None

try:
    from backend.main import app as real_app
except BaseException as e:
    startup_error = traceback.format_exc()

async def app(scope, receive, send):
    """Resilient ASGI application entrypoint for Vercel Serverless Functions."""
    if startup_error or real_app is None:
        if scope["type"] == "lifespan":
            while True:
                message = await receive()
                if message["type"] == "lifespan.startup":
                    await send({"type": "lifespan.startup.complete"})
                elif message["type"] == "lifespan.shutdown":
                    await send({"type": "lifespan.shutdown.complete"})
                    return
        elif scope["type"] == "http":
            err_text = startup_error or "Application failed to initialize."
            body = f"NEXORA AI Serverless Startup Error:\n\n{err_text}".encode("utf-8")
            await send({
                "type": "http.response.start",
                "status": 500,
                "headers": [
                    (b"content-type", b"text/plain; charset=utf-8"),
                    (b"content-length", str(len(body)).encode("utf-8")),
                    (b"access-control-allow-origin", b"*"),
                ],
            })
            await send({
                "type": "http.response.body",
                "body": body,
                "more_body": False,
            })
            return

    await real_app(scope, receive, send)
