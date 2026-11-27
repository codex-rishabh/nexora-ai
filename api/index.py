import sys
import os
from pathlib import Path

# Resolve project root and insert into sys.path
ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

# Ensure serverless execution environment
os.environ["VERCEL"] = "1"
os.environ.setdefault("DB_TYPE", "sqlite")

from backend.main import app
