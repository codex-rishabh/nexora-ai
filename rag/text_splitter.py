import re
from typing import List
from rag.document_loader import DocumentChunk

class RecursiveCharacterTextSplitter:
    """Splits document text into overlapping chunks while preserving sentence boundaries and metadata."""

    def __init__(self, chunk_size: int = 800, chunk_overlap: int = 150):
        self.chunk_size = chunk_size
        self.chunk_overlap = chunk_overlap
        self.separators = ["\n\n", "\n", ". ", " ", ""]

    def _split_text(self, text: str, separators: List[str]) -> List[str]:
        final_chunks = []
        separator = separators[-1]
        for s in separators:
            if s == "":
                separator = s
                break
            if s in text:
                separator = s
                break

        splits = text.split(separator) if separator else list(text)

        current_doc = []
        total_len = 0

        for piece in splits:
            piece_len = len(piece)
            if total_len + piece_len + (len(separator) if current_doc else 0) <= self.chunk_size:
                current_doc.append(piece)
                total_len += piece_len + (len(separator) if current_doc else 0)
            else:
                if current_doc:
                    chunk_text = separator.join(current_doc).strip()
                    if chunk_text:
                        final_chunks.append(chunk_text)
                    # Handle overlap by keeping the trailing items
                    while current_doc and total_len > self.chunk_overlap:
                        removed = current_doc.pop(0)
                        total_len -= len(removed) + (len(separator) if current_doc else 0)
                current_doc.append(piece)
                total_len += piece_len

        if current_doc:
            chunk_text = separator.join(current_doc).strip()
            if chunk_text:
                final_chunks.append(chunk_text)

        return final_chunks

    def split_documents(self, documents: List[DocumentChunk]) -> List[DocumentChunk]:
        """Splits a list of document chunks into smaller pieces while carrying over metadata."""
        split_chunks = []
        global_chunk_idx = 0
        for doc in documents:
            if len(doc.content) <= self.chunk_size:
                meta = dict(doc.metadata)
                meta["chunk_index"] = global_chunk_idx
                split_chunks.append(DocumentChunk(content=doc.content, metadata=meta))
                global_chunk_idx += 1
            else:
                text_pieces = self._split_text(doc.content, self.separators)
                for piece in text_pieces:
                    meta = dict(doc.metadata)
                    meta["chunk_index"] = global_chunk_idx
                    split_chunks.append(DocumentChunk(content=piece, metadata=meta))
                    global_chunk_idx += 1
        return split_chunks
