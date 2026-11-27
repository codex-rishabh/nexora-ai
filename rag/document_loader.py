import os
from typing import List, Dict, Any
from pathlib import Path
import pypdf
import docx

from core.exceptions import ValidationError
from core.logging_config import logger

class DocumentChunk:
    """Represents an extracted and enriched chunk of document text."""
    def __init__(self, content: str, metadata: Dict[str, Any]):
        self.content = content
        self.metadata = metadata

    def to_dict(self) -> Dict[str, Any]:
        return {
            "content": self.content,
            "metadata": self.metadata
        }

class DocumentLoader:
    """Loads and extracts text and metadata from PDF, DOCX, and TXT documents."""

    @staticmethod
    def load_txt(file_path: str) -> List[DocumentChunk]:
        encodings = ["utf-8", "latin-1", "cp1252"]
        content = ""
        for enc in encodings:
            try:
                with open(file_path, "r", encoding=enc) as f:
                    content = f.read()
                break
            except (UnicodeDecodeError, UnicodeError):
                continue

        filename = Path(file_path).name
        return [
            DocumentChunk(
                content=content.strip(),
                metadata={"filename": filename, "file_type": "txt", "page_number": 1}
            )
        ]

    @staticmethod
    def load_pdf(file_path: str) -> List[DocumentChunk]:
        chunks = []
        filename = Path(file_path).name
        try:
            reader = pypdf.PdfReader(file_path)
            total_pages = len(reader.pages)
            for page_idx, page in enumerate(reader.pages):
                text = page.extract_text() or ""
                if text.strip():
                    chunks.append(
                        DocumentChunk(
                            content=text.strip(),
                            metadata={
                                "filename": filename,
                                "file_type": "pdf",
                                "page_number": page_idx + 1,
                                "total_pages": total_pages
                            }
                        )
                    )
        except Exception as e:
            logger.error(f"Error reading PDF {file_path}: {e}")
            raise ValidationError(f"Failed to read PDF file: {str(e)}")
        return chunks

    @staticmethod
    def load_docx(file_path: str) -> List[DocumentChunk]:
        filename = Path(file_path).name
        try:
            doc = docx.Document(file_path)
            paragraphs = [p.text for p in doc.paragraphs if p.text.strip()]
            full_text = "\n\n".join(paragraphs)
            return [
                DocumentChunk(
                    content=full_text,
                    metadata={"filename": filename, "file_type": "docx", "page_number": 1}
                )
            ]
        except Exception as e:
            logger.error(f"Error reading DOCX {file_path}: {e}")
            raise ValidationError(f"Failed to read DOCX file: {str(e)}")

    @classmethod
    def load(cls, file_path: str) -> List[DocumentChunk]:
        """Dispatches to the correct loader based on file extension."""
        ext = Path(file_path).suffix.lower().lstrip(".")
        if ext == "txt":
            return cls.load_txt(file_path)
        elif ext == "pdf":
            return cls.load_pdf(file_path)
        elif ext in ("docx", "doc"):
            return cls.load_docx(file_path)
        else:
            raise ValidationError(f"Unsupported document format: {ext}")
