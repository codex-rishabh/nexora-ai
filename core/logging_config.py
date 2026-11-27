import logging
import sys
import os
import re
from pathlib import Path

is_serverless = any([
    bool(os.environ.get("VERCEL")),
    bool(os.environ.get("VERCEL_ENV")),
    "AWS_LAMBDA_FUNCTION_NAME" in os.environ,
    "LAMBDA_TASK_ROOT" in os.environ
])

LOG_DIR = Path("/tmp/storage/logs") if is_serverless else Path(__file__).resolve().parent.parent / "storage" / "logs"
try:
    os.makedirs(LOG_DIR, exist_ok=True)
except Exception:
    pass
LOG_FILE = LOG_DIR / "nexora.log"

SENSITIVE_PATTERNS = [
    re.compile(r"(api[_-]?key\s*[:=]\s*['\"]?)([^'\"\s]+)", re.IGNORECASE),
    re.compile(r"(password\s*[:=]\s*['\"]?)([^'\"\s]+)", re.IGNORECASE),
    re.compile(r"(bearer\s+)([\w\-\.]+)", re.IGNORECASE),
    re.compile(r"(AIzaSy[A-Za-z0-9_-]{33})"),  # Google API key pattern
]

class SensitiveDataFilter(logging.Filter):
    """Filter that masks sensitive tokens, passwords, and API keys."""
    def filter(self, record: logging.LogRecord) -> bool:
        if isinstance(record.msg, str):
            msg = record.msg
            for pattern in SENSITIVE_PATTERNS:
                msg = pattern.sub(r"\1***MASKED***", msg)
            record.msg = msg
        return True

def setup_logging(debug: bool = True) -> logging.Logger:
    logger = logging.getLogger("nexora")
    logger.setLevel(logging.DEBUG if debug else logging.INFO)

    if not logger.handlers:
        # Console Handler
        c_handler = logging.StreamHandler(sys.stdout)
        c_handler.setLevel(logging.DEBUG if debug else logging.INFO)
        c_format = logging.Formatter(
            "%(asctime)s | %(levelname)-7s | %(name)s [%(filename)s:%(lineno)d] - %(message)s"
        )
        c_handler.setFormatter(c_format)
        c_handler.addFilter(SensitiveDataFilter())
        logger.addHandler(c_handler)

        # File Handler (strictly disabled on serverless runtimes)
        if not is_serverless:
            try:
                f_handler = logging.FileHandler(LOG_FILE, encoding="utf-8")
                f_handler.setLevel(logging.INFO)
                f_format = logging.Formatter(
                    "%(asctime)s | %(levelname)-7s | %(name)s [%(filename)s:%(lineno)d] - %(message)s"
                )
                f_handler.setFormatter(f_format)
                f_handler.addFilter(SensitiveDataFilter())
                logger.addHandler(f_handler)
            except Exception as e:
                logger.warning(f"Failed to setup file logging handler: {e}")

    return logger

logger = setup_logging()
