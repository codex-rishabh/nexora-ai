from fastapi import APIRouter, UploadFile, File, Form, Query, status
from typing import List, Dict, Any

from backend.dependencies import DbSession
from services.document_service import document_service

router = APIRouter(prefix="/documents", tags=["Documents (RAG)"])

@router.post("/upload", status_code=status.HTTP_201_CREATED)
async def upload_document(
    db: DbSession,
    file: UploadFile = File(...),
    session_id: str = Form(...)
):
    """Uploads and indexes a document for session-isolated RAG retrieval."""
    file_bytes = await file.read()
    ext = file.filename.split(".")[-1].lower() if "." in file.filename else ""
    doc = document_service.upload_and_index(
        db=db,
        session_id=session_id,
        filename=file.filename,
        file_bytes=file_bytes,
        file_type=ext
    )
    return {
        "success": True,
        "message": f"Successfully indexed '{doc.filename}'",
        "document": doc.to_dict()
    }

@router.get("", status_code=status.HTTP_200_OK)
def list_documents(db: DbSession, session_id: str = Query(...)):
    """Lists all documents indexed for the active session."""
    docs = document_service.list_documents(db, session_id=session_id)
    return [d.to_dict() for d in docs]

@router.delete("/{document_id}", status_code=status.HTTP_200_OK)
def delete_document(document_id: str, db: DbSession, session_id: str = Query(...)):
    """Removes a document from the session database and vector store."""
    document_service.delete_document(db, session_id=session_id, document_id=document_id)
    return {"success": True, "message": "Document deleted successfully"}
