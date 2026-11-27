import os
import json
import sqlite3
import numpy as np
from pathlib import Path
from typing import List, Dict, Any, Optional

from core.config import settings
from core.logging_config import logger
from rag.document_loader import DocumentChunk

VECTOR_DIR = Path(settings.STORAGE_DIR) / "vector_store"
try:
    os.makedirs(VECTOR_DIR, exist_ok=True)
except Exception:
    pass
VECTOR_DB_PATH = str(VECTOR_DIR / "vectors.db")

class PersistentVectorStore:
    """Thread-safe, session-isolated vector database using SQLite and NumPy cosine similarity."""

    def __init__(self, db_path: str = VECTOR_DB_PATH):
        self.db_path = db_path
        self._init_db()

    def _get_connection(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn

    def _init_db(self):
        try:
            with self._get_connection() as conn:
                conn.execute("""
                    CREATE TABLE IF NOT EXISTS vector_chunks (
                        id TEXT PRIMARY KEY,
                        session_id TEXT NOT NULL,
                        document_id TEXT NOT NULL,
                        content TEXT NOT NULL,
                        metadata_json TEXT NOT NULL,
                        embedding_blob BLOB NOT NULL
                    )
                """)
                conn.execute("CREATE INDEX IF NOT EXISTS ix_vc_session ON vector_chunks(session_id)")
                conn.execute("CREATE INDEX IF NOT EXISTS ix_vc_doc ON vector_chunks(document_id)")
                conn.commit()
        except Exception as e:
            logger.warning(f"Vector store database initialization notice: {e}")

    def add_chunks(
        self,
        session_id: str,
        document_id: str,
        chunks: List[DocumentChunk],
        embeddings: List[List[float]]
    ) -> int:
        """Stores document chunks with their vector embeddings."""
        if not chunks:
            return 0

        with self._get_connection() as conn:
            for idx, (chunk, emb) in enumerate(zip(chunks, embeddings)):
                chunk_id = f"{document_id}_{idx}"
                emb_arr = np.array(emb, dtype=np.float32)
                conn.execute(
                    """
                    INSERT OR REPLACE INTO vector_chunks (id, session_id, document_id, content, metadata_json, embedding_blob)
                    VALUES (?, ?, ?, ?, ?, ?)
                    """,
                    (
                        chunk_id,
                        session_id,
                        document_id,
                        chunk.content,
                        json.dumps(chunk.metadata),
                        emb_arr.tobytes()
                    )
                )
            conn.commit()
        logger.info(f"Stored {len(chunks)} chunks in vector store for doc {document_id} (session: {session_id})")
        return len(chunks)

    def similarity_search(
        self,
        session_id: str,
        query_embedding: List[float],
        top_k: int = 4,
        similarity_threshold: float = 0.40
    ) -> List[Dict[str, Any]]:
        """Retrieves the top-k most similar chunks for a specific session."""
        with self._get_connection() as conn:
            cursor = conn.execute(
                "SELECT id, document_id, content, metadata_json, embedding_blob FROM vector_chunks WHERE session_id = ?",
                (session_id,)
            )
            rows = cursor.fetchall()

        if not rows:
            return []

        q_vec = np.array(query_embedding, dtype=np.float32)
        q_norm = np.linalg.norm(q_vec)
        if q_norm == 0:
            return []

        scored_results = []
        for r in rows:
            emb_vec = np.frombuffer(r["embedding_blob"], dtype=np.float32)
            emb_norm = np.linalg.norm(emb_vec)
            if emb_norm == 0:
                continue

            similarity = float(np.dot(q_vec, emb_vec) / (q_norm * emb_norm))
            if similarity >= similarity_threshold:
                meta = json.loads(r["metadata_json"])
                scored_results.append({
                    "id": r["id"],
                    "document_id": r["document_id"],
                    "content": r["content"],
                    "metadata": meta,
                    "similarity": round(similarity, 4)
                })

        # Sort descending by similarity score
        scored_results.sort(key=lambda x: x["similarity"], reverse=True)
        return scored_results[:top_k]

    def delete_document(self, session_id: str, document_id: str) -> int:
        """Deletes all chunks belonging to a specific document."""
        with self._get_connection() as conn:
            cursor = conn.execute(
                "DELETE FROM vector_chunks WHERE session_id = ? AND document_id = ?",
                (session_id, document_id)
            )
            deleted_count = cursor.rowcount
            conn.commit()
        logger.info(f"Removed {deleted_count} chunks from vector store for doc {document_id}")
        return deleted_count

    def delete_session(self, session_id: str) -> int:
        """Purges all vectors for a given session."""
        with self._get_connection() as conn:
            cursor = conn.execute("DELETE FROM vector_chunks WHERE session_id = ?", (session_id,))
            deleted_count = cursor.rowcount
            conn.commit()
        return deleted_count

    def get_session_chunk_count(self, session_id: str) -> int:
        """Returns the total number of indexed chunks for a session."""
        with self._get_connection() as conn:
            cursor = conn.execute("SELECT COUNT(*) FROM vector_chunks WHERE session_id = ?", (session_id,))
            return cursor.fetchone()[0]

vector_store = PersistentVectorStore()
