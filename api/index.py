import sys
import os

def app(environ, start_response):
    """Pure Python Standard Library WSGI Handler - Zero External Dependencies."""
    out = []
    out.append(f"Python Version: {sys.version}")
    out.append(f"Current Directory: {os.getcwd()}")
    out.append(f"Directory Contents: {os.listdir('.')}")
    
    # Test importing key dependencies
    packages = ["fastapi", "uvicorn", "pydantic", "google.genai", "sqlalchemy", "numpy", "slowapi"]
    for pkg in packages:
        try:
            mod = __import__(pkg)
            ver = getattr(mod, "__version__", "installed")
            out.append(f"  [OK] {pkg}: {ver}")
        except Exception as e:
            out.append(f"  [FAIL] {pkg}: {e}")

    body = "\n".join(out).encode("utf-8")
    start_response("200 OK", [
        ("Content-Type", "text/plain; charset=utf-8"),
        ("Content-Length", str(len(body))),
        ("Access-Control-Allow-Origin", "*"),
    ])
    return [body]
