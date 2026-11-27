import re
from pathlib import Path
from typing import Dict, Any, Tuple
from core.exceptions import ValidationError, SecurityGuardrailError

# Magic byte signatures for authorized file formats
FILE_SIGNATURES: Dict[str, List[bytes]] = {
    "pdf": [b"%PDF-"],
    "png": [b"\x89PNG\r\n\x1a\n"],
    "jpg": [b"\xff\xd8\xff"],
    "jpeg": [b"\xff\xd8\xff"],
    "webp": [b"RIFF"],
    "docx": [b"PK\x03\x04"],
    "wav": [b"RIFF"],
    "mp3": [b"ID3", b"\xff\xfb", b"\xff\xf3", b"\xff\xf2"],
    "ogg": [b"OggS"],
    "webm": [b"\x1a\x45\xdf\xa3"]
}

class FileValidator:
    """Enforces strict MIME, magic bytes signature, size, and filename sanitization."""

    @staticmethod
    def sanitize_filename(filename: str) -> str:
        """Strips path traversal sequences and dangerous characters."""
        clean = Path(filename).name
        # Remove traversal tokens
        clean = re.sub(r"\.\.+", "", clean)
        # Keep alphanumeric, underscores, hyphens, and dots
        clean = re.sub(r"[^\w\.-]", "_", clean)
        if not clean or clean.startswith("."):
            clean = f"file_{clean}"
        return clean[:120]

    @classmethod
    def validate_file(
        cls,
        filename: str,
        file_bytes: bytes,
        max_size_mb: int = 15
    ) -> Tuple[str, str]:
        """Validates extension, size, and binary magic bytes signature."""
        if not file_bytes:
            raise ValidationError("Uploaded file is empty.")

        max_bytes = max_size_mb * 1024 * 1024
        if len(file_bytes) > max_bytes:
            raise ValidationError(f"File size exceeds maximum allowed {max_size_mb} MB.")

        safe_name = cls.sanitize_filename(filename)
        ext = safe_name.split(".")[-1].lower() if "." in safe_name else ""

        if ext == "txt":
            # For plain text, verify valid UTF-8/ASCII encoding
            try:
                file_bytes[:1024].decode("utf-8")
            except UnicodeDecodeError:
                raise SecurityGuardrailError("Text file contains invalid binary sequences.")
            return safe_name, "txt"

        if ext not in FILE_SIGNATURES:
            raise ValidationError(f"Unsupported file extension: .{ext}")

        signatures = FILE_SIGNATURES[ext]
        has_valid_signature = False
        for sig in signatures:
            if file_bytes.startswith(sig):
                has_valid_signature = True
                break

        # WEBP and WAV are both RIFF-based; check secondary sub-signature
        if has_valid_signature and ext == "webp":
            if len(file_bytes) < 16 or b"WEBP" not in file_bytes[8:16]:
                has_valid_signature = False

        if has_valid_signature and ext == "wav":
            if len(file_bytes) < 16 or b"WAVE" not in file_bytes[8:16]:
                has_valid_signature = False

        if not has_valid_signature:
            raise SecurityGuardrailError(
                f"File content signature does not match claimed extension .{ext}. Potential disguised file."
            )

        return safe_name, ext

file_validator = FileValidator()
