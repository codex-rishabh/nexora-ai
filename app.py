"""NEXORA AI - Unified Launcher

Usage:
    python app.py --backend     # Run FastAPI Backend Server on port 8000
    python app.py --frontend    # Run Streamlit Frontend App on port 8501
    python app.py               # Display instructions and status
"""

import sys
import subprocess
from core.config import settings
from core.logging_config import logger
from backend.main import app

def run_backend():
    logger.info(f"Starting FastAPI Backend on {settings.BACKEND_HOST}:{settings.BACKEND_PORT}...")
    import uvicorn
    uvicorn.run("backend.main:app", host=settings.BACKEND_HOST, port=settings.BACKEND_PORT, reload=settings.DEBUG)

def run_frontend():
    logger.info(f"Starting Streamlit Frontend on port {settings.FRONTEND_PORT}...")
    subprocess.run([
        sys.executable, "-m", "streamlit", "run",
        "frontend/streamlit_app.py",
        "--server.port", str(settings.FRONTEND_PORT),
        "--server.address", "127.0.0.1"
    ])

def main():
    if "--backend" in sys.argv:
        run_backend()
    elif "--frontend" in sys.argv:
        run_frontend()
    else:
        print("=" * 60)
        print("✨ NEXORA AI - Multimodal AI Companion Platform")
        print("=" * 60)
        print("Commands:")
        print("  python app.py --backend   -> Launches FastAPI Backend (Port 8000)")
        print("  python app.py --frontend  -> Launches Streamlit UI (Port 8501)")
        print("=" * 60)

if __name__ == "__main__":
    main()
