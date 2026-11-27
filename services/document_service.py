import os
import re
from pathlib import Path
from typing import List, Optional, Dict, Any
from sqlalchemy.orm import Session
from datetime import datetime, timezone

from core.config import settings
from core.exceptions import ValidationError, ResourceNotFoundError, SecurityGuardrailError
from core.logging_config import logger
from models import Document, DocumentMetadata
from rag.rag_pipeline import rag_pipeline
from rag.vector_store import vector_store
from safety.file_validator import file_validator

class DocumentService:
    def sanitize_filename(self, filename: str) -> str:
        """Sanitizes filename against path traversal and special characters."""
        return file_validator.sanitize_filename(filename)

    def upload_and_index(
        self,
        db: Session,
        session_id: str,
        filename: str,
        file_bytes: bytes,
        file_type: str
    ) -> Document:
        """Stores file on disk, creates DB record, and indexes into RAG pipeline."""
        # Validate magic bytes signature, extension, and size
        safe_name, validated_ext = file_validator.validate_file(
            filename=filename,
            file_bytes=file_bytes,
            max_size_mb=settings.MAX_UPLOAD_SIZE_MB
        )

        if validated_ext not in ("pdf", "docx", "txt"):
            raise ValidationError(f"Unsupported document format '{validated_ext}'. Allowed: pdf, docx, txt")

        # Store in session-specific directory
        session_dir = Path(settings.UPLOAD_DIR) / session_id
        os.makedirs(session_dir, exist_ok=True)
        storage_path = session_dir / safe_name

        with open(storage_path, "wb") as f:
            f.write(file_bytes)

        # 1. Create Document in DB
        doc = Document(
            session_id=session_id,
            filename=safe_name,
            file_type=file_type,
            storage_path=str(storage_path),
            file_size_bytes=len(file_bytes),
            processing_status="indexing"
        )
        db.add(doc)
        db.commit()
        db.refresh(doc)

        try:
            # 2. Ingest through RAG pipeline
            ingest_result = rag_pipeline.ingest_document(
                file_path=str(storage_path),
                filename=safe_name,
                session_id=session_id,
                document_id=doc.id
            )

            # 3. Create DocumentMetadata
            meta = DocumentMetadata(
                document_id=doc.id,
                chunk_count=ingest_result["chunk_count"],
                sha256_hash=ingest_result["sha256"]
            )
            db.add(meta)
            doc.processing_status = "indexed"
            db.commit()
            db.refresh(doc)
            logger.info(f"Successfully indexed document {doc.id} ({safe_name}) with {meta.chunk_count} chunks.")
        except Exception as e:
            logger.error(f"Failed to index document {doc.id}: {e}", exc_info=True)
            doc.processing_status = "failed"
            db.commit()
            raise ValidationError(f"Document parsing/indexing failed: {str(e)}")

        return doc

    def list_documents(self, db: Session, session_id: str) -> List[Document]:
        """Lists all uploaded documents for a session."""
        return (
            db.query(Document)
            .filter(Document.session_id == session_id)
            .order_by(Document.created_at.desc())
            .all()
        )

    def delete_document(self, db: Session, session_id: str, document_id: str) -> bool:
        """Deletes a document from DB, disk storage, and vector store."""
        doc = (
            db.query(Document)
            .filter(Document.id == document_id, Document.session_id == session_id)
            .first()
        )
        if not doc:
            raise ResourceNotFoundError("Document not found or access denied")

        # 1. Remove vector chunks
        vector_store.delete_document(session_id=session_id, document_id=doc.id)

        # 2. Remove file from storage
        try:
            if os.path.exists(doc.storage_path):
                os.remove(doc.storage_path)
        except Exception as e:
            logger.warning(f"Could not remove physical file {doc.storage_path}: {e}")

        # 3. Remove DB record (cascades to DocumentMetadata)
        db.delete(doc)
        db.commit()
        logger.info(f"Deleted document {document_id} for session {session_id}")
        return True

document_service = DocumentService()
