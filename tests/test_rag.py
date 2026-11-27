import os
import io
import uuid
import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session
import pypdf
import docx

from core.database import SessionLocal
from backend.main import app
from rag.document_loader import DocumentLoader, DocumentChunk
from rag.text_splitter import RecursiveCharacterTextSplitter
from rag.embeddings import LocalEmbeddingProvider
from rag.vector_store import PersistentVectorStore
from rag.rag_pipeline import RAGPipeline
from services.document_service import DocumentService
from services.chat_service import ChatService
from ai.llm_provider import BaseLLMProvider
from models import Document

client = TestClient(app)

class MockRAGLLMProvider(BaseLLMProvider):
    def check_availability(self):
        return {"provider": "Mock RAG", "configured": True}

    def generate_response(self, messages, system_instruction, **kwargs):
        # Assert system instruction contains grounded context
        if "<retrieved_documents>" in system_instruction:
            return "Based on your uploaded document, the company was founded in 2024."
        return "I could not find that information in your documents."

@pytest.fixture
def sample_txt_file(tmp_path):
    f = tmp_path / "sample_policy.txt"
    f.write_text("NEXORA AI was established in 2024 to build empathetic, multimodal AI companions.", encoding="utf-8")
    return str(f)

@pytest.fixture
def sample_docx_file(tmp_path):
    f = tmp_path / "sample_guide.docx"
    doc = docx.Document()
    doc.add_heading("NEXORA Guide", level=1)
    doc.add_paragraph("This guide explains how to use grounding and box breathing exercises.")
    doc.save(str(f))
    return str(f)

def test_document_loader_txt(sample_txt_file):
    """Verify loading text document returns valid DocumentChunk."""
    chunks = DocumentLoader.load(sample_txt_file)
    assert len(chunks) == 1
    assert "NEXORA AI was established" in chunks[0].content
    assert chunks[0].metadata["file_type"] == "txt"

def test_document_loader_docx(sample_docx_file):
    """Verify loading docx document returns valid DocumentChunk."""
    chunks = DocumentLoader.load(sample_docx_file)
    assert len(chunks) == 1
    assert "box breathing" in chunks[0].content
    assert chunks[0].metadata["file_type"] == "docx"

def test_text_splitter():
    """Verify recursive character chunking preserves metadata."""
    splitter = RecursiveCharacterTextSplitter(chunk_size=50, chunk_overlap=10)
    chunk = DocumentChunk(
        content="First sentence here. Second sentence goes here. Third sentence is quite long.",
        metadata={"filename": "test.txt", "page_number": 1}
    )
    splits = splitter.split_documents([chunk])
    assert len(splits) > 1
    for s in splits:
        assert s.metadata["filename"] == "test.txt"
        assert "chunk_index" in s.metadata

def test_local_embeddings():
    """Verify local embedding provider produces normalized float vectors."""
    provider = LocalEmbeddingProvider(dimension=128)
    vec = provider.embed_text("Empathetic multimodal companion")
    assert len(vec) == 128
    import numpy as np
    norm = np.linalg.norm(np.array(vec))
    assert abs(norm - 1.0) < 1e-4

def test_vector_store_session_isolation(tmp_path):
    """Verify vector search strictly isolates documents by session."""
    db_file = str(tmp_path / "test_vec.db")
    vs = PersistentVectorStore(db_path=db_file)
    provider = LocalEmbeddingProvider(dimension=128)

    session_1 = "sess_user_1"
    session_2 = "sess_user_2"

    chunk_1 = DocumentChunk("Confidential financial report for User 1", {"filename": "finance.txt", "page_number": 1})
    emb_1 = provider.embed_documents([chunk_1.content])
    vs.add_chunks(session_1, "doc_1", [chunk_1], emb_1)

    chunk_2 = DocumentChunk("Personal medical wellness log for User 2", {"filename": "health.txt", "page_number": 1})
    emb_2 = provider.embed_documents([chunk_2.content])
    vs.add_chunks(session_2, "doc_2", [chunk_2], emb_2)

    # User 1 searches for finance
    q_emb = provider.embed_text("financial report")
    res_1 = vs.similarity_search(session_1, q_emb, top_k=2, similarity_threshold=0.1)
    assert len(res_1) == 1
    assert res_1[0]["document_id"] == "doc_1"

    # User 2 searches for finance (should NOT see User 1's doc)
    res_2 = vs.similarity_search(session_2, q_emb, top_k=2, similarity_threshold=0.1)
    assert all(r["document_id"] != "doc_1" for r in res_2)

def test_document_service_and_chat_integration(sample_txt_file):
    """Verify end-to-end document upload, indexing, and chat citation integration."""
    db: Session = SessionLocal()
    doc_svc = DocumentService()
    session_id = f"rag_test_session_{uuid.uuid4().hex[:8]}"

    try:
        with open(sample_txt_file, "rb") as f:
            content = f.read()

        # Ingest document
        doc = doc_svc.upload_and_index(
            db=db,
            session_id=session_id,
            filename="policy.txt",
            file_bytes=content,
            file_type="txt"
        )
        assert doc.id is not None
        assert doc.processing_status == "indexed"
        assert doc.meta.chunk_count >= 1

        # List documents
        docs = doc_svc.list_documents(db, session_id=session_id)
        assert len(docs) == 1

        # Test Chat with Grounding Context
        chat_svc = ChatService(provider=MockRAGLLMProvider())
        chat_res = chat_svc.send_message(
            db=db,
            session_id=session_id,
            conversation_id=None,
            content="When was NEXORA AI established?",
            tone="concise"
        )
        assert "conversation_id" in chat_res
        assert len(chat_res["citations"]) >= 1
        assert chat_res["citations"][0]["filename"] == "policy.txt"
        assert "2024" in chat_res["assistant_message"]["content"]

        # Clean up: delete document and conversation
        doc_svc.delete_document(db, session_id=session_id, document_id=doc.id)
        assert len(doc_svc.list_documents(db, session_id=session_id)) == 0
        chat_svc.delete_conversation(db, chat_res["conversation_id"], session_id)
    finally:
        db.close()

def test_api_documents_endpoints(sample_txt_file):
    """Verify REST API upload, list, and delete endpoints."""
    session_id = f"api_rag_session_{uuid.uuid4().hex[:8]}"

    with open(sample_txt_file, "rb") as f:
        file_bytes = f.read()

    # Upload document
    res = client.post(
        "/api/v1/documents/upload",
        data={"session_id": session_id},
        files={"file": ("policy.txt", file_bytes, "text/plain")}
    )
    assert res.status_code == 201
    data = res.json()
    assert data["success"] is True
    doc_id = data["document"]["id"]

    # List documents
    list_res = client.get(f"/api/v1/documents?session_id={session_id}")
    assert list_res.status_code == 200
    docs = list_res.json()
    assert len(docs) == 1
    assert docs[0]["id"] == doc_id

    # Delete document
    del_res = client.delete(f"/api/v1/documents/{doc_id}?session_id={session_id}")
    assert del_res.status_code == 200
    assert del_res.json()["success"] is True

    # Verify list is empty
    empty_res = client.get(f"/api/v1/documents?session_id={session_id}")
    assert len(empty_res.json()) == 0
