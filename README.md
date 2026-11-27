# NEXORA AI – Multimodal AI Companion
**RAG-Based Intelligent Communication Platform**

---

## 1. Project Overview

**NEXORA AI** is an intelligent, multimodal AI companion and document-grounded research platform. It combines conversational intelligence, multimodal input/output (text, image vision, voice audio, document comprehension), Retrieval-Augmented Generation (RAG) with verifiable citations, empathetic emotional support, and strict safety guardrails.

---

## 2. System Architecture

The application is structured into decoupled, modular tiers:

- **Frontend**: **Streamlit** modern conversational user interface (no React/Node needed). Features live system health indicators, conversation history management, document upload and inspection, multimodal attachment docks (images and voice recordings), and audio playback.
- **Backend**: **FastAPI** asynchronous REST API with Pydantic v2 validation, SlowAPI rate limiting, and structured JSON responses.
- **Relational Database**: **MySQL 8.0+** managed via **SQLAlchemy 2.0** ORM and **Alembic** migrations. (Includes automatic SQLite testing fallback for standalone local tests).
- **RAG Architecture**: Modular pipeline with PDF (`pypdf`), DOCX (`python-docx`), and TXT loaders, recursive character chunker, session-isolated persistent vector database, cosine similarity semantic retrieval, and untrusted XML prompt sandboxing.
- **Multimodal AI Layer**: **Google Gemini** (`gemini-2.5-flash` / `gemini-1.5-pro` via `google-genai` SDK) for conversation, vision question answering, and native audio transcription, paired with **gTTS** for speech synthesis.
- **Safety & Guardrails**: Magic byte binary file signature validation, prompt injection defense, harmful request moderation, and dual-layer crisis intervention with verified Indian emergency helplines.

```
NEXORA AI/
│
├── app.py                      # Unified CLI launcher (--backend, --frontend)
├── requirements.txt            # Python dependencies
├── .env.example                # Example environment variable template
├── .env                        # Local active configuration
├── README.md                   # Comprehensive platform documentation
│
├── backend/
│   ├── main.py                 # FastAPI application entrypoint & middleware
│   ├── dependencies.py         # Database session dependencies
│   └── routes/
│       ├── chat.py             # Chat message & model status routes
│       ├── conversations.py    # Conversation CRUD endpoints
│       ├── documents.py        # Document upload & RAG management
│       └── multimodal.py       # Vision, voice transcription & TTS endpoints
│
├── frontend/
│   ├── streamlit_app.py        # Streamlit user interface
│   ├── session_manager.py      # Session state & backend API communication
│   └── components.py           # Custom CSS & reusable UI components
│
├── core/
│   ├── config.py               # Pydantic BaseSettings & environment loader
│   ├── database.py             # SQLAlchemy 2.0 engine & session factory
│   ├── exceptions.py           # Custom exception hierarchy
│   └── logging_config.py       # Structured logging with sensitive data masking
│
├── models/
│   ├── __init__.py             # ORM exports
│   ├── conversation.py         # Conversation entity
│   ├── message.py              # Message entity (text, image, audio, doc)
│   ├── document.py             # Document & DocumentMetadata entities
│   ├── session_preference.py   # User persona & audio preferences
│   └── safety_event.py         # Audit logging for safety/crisis events
│
├── ai/
│   ├── llm_provider.py         # Abstract & Gemini LLM provider implementation
│   ├── prompt_templates.py     # Personas (empathetic, concise, detailed)
│   ├── vision.py               # Image validation & Gemini Vision analysis
│   ├── speech_to_text.py       # Audio note speech transcription
│   └── text_to_speech.py       # Text-to-speech audio synthesis (gTTS)
│
├── rag/
│   ├── document_loader.py      # PDF, DOCX, TXT loaders
│   ├── text_splitter.py        # Recursive character text chunker
│   ├── embeddings.py           # Gemini & local normalized vector embeddings
│   ├── vector_store.py         # Persistent session-isolated vector database
│   └── rag_pipeline.py         # Ingestion, retrieval & untrusted prompt sandbox
│
├── emotional_support/
│   ├── emotion_analyzer.py     # Sentiment & emotion classifier
│   └── support_engine.py       # Box breathing, 5-4-3-2-1 grounding exercises
│
├── safety/
│   ├── file_validator.py       # Magic bytes & path traversal protection
│   ├── prompt_injection.py     # Jailbreak & system prompt disclosure defense
│   ├── moderation.py           # Illicit & hazardous content blocking
│   └── crisis_detection.py     # Crisis detection & Indian emergency helplines
│
├── services/
│   ├── chat_service.py         # Chat turn orchestration & history persistence
│   ├── document_service.py     # Document indexing & lifecycle management
│   └── multimodal_service.py   # Vision, voice & speech synthesis pipeline
│
├── database/
│   └── migrations/             # Alembic migration scripts
│
├── storage/                    # Persistent storage (uploads, generated, vector DB)
└── tests/
    ├── test_foundation.py      # Database models, config & health tests
    ├── test_chat.py            # Conversation CRUD & LLM chat tests
    ├── test_rag.py             # Document loading, vector store & RAG tests
    ├── test_multimodal.py      # Vision, STT & TTS tests
    ├── test_emotional_support.py # Emotion analysis & crisis intervention tests
    └── test_security.py        # Magic bytes, prompt injection & moderation tests
```

---

## 3. Installation & Setup Instructions

### Step 1: Clone or Navigate to the Workspace
```bash
cd "c:\Users\Rishabh Kumar\OneDrive\Desktop\NEXORA AI"
```

### Step 2: Initialize Virtual Environment & Install Dependencies
```bash
python -m venv .venv
.\.venv\Scripts\activate
python -m pip install -r requirements.txt
```

### Step 3: Configure Environment Variables
Copy `.env.example` to `.env`:
```bash
copy .env.example .env
```
Edit `.env` to configure your settings:
```env
# Server
ENVIRONMENT=development
DEBUG=True

# Database Configuration (MySQL)
DB_TYPE=mysql
MYSQL_HOST=127.0.0.1
MYSQL_PORT=3306
MYSQL_USER=root
MYSQL_PASSWORD=your_mysql_password
MYSQL_DATABASE=nexora_ai

# Google Gemini API Key
GEMINI_API_KEY=your_google_gemini_api_key_here
GEMINI_MODEL=gemini-2.5-flash

# Storage & Guardrails
MAX_UPLOAD_SIZE_MB=15
RATE_LIMIT_PER_MINUTE=60
```
*(Note: If testing offline or before setting up MySQL, set `DB_TYPE=sqlite` to use local SQLite).*

### Step 4: Run Database Migrations
Ensure MySQL is running, then apply the Alembic migration:
```bash
python -m alembic upgrade head
```

---

## 4. Running the Application

### Option A: Start Using the Unified Launcher
Open two terminal windows:

**Terminal 1 – Start the FastAPI Backend (Port 8000):**
```bash
python app.py --backend
```

**Terminal 2 – Start the Streamlit Frontend (Port 8501):**
```bash
python app.py --frontend
```

Open your browser at: **`http://localhost:8501`**

Interactive API Swagger documentation is available at: **`http://localhost:8000/docs`**

---

## 5. API Endpoint Documentation

| Method | Endpoint | Description |
| :--- | :--- | :--- |
| `GET` | `/` | Root service status and metadata |
| `GET` | `/api/v1/health` | Backend health check |
| `GET` | `/api/v1/db-check` | Database connectivity check |
| `POST` | `/api/v1/conversations` | Create a new conversation session |
| `GET` | `/api/v1/conversations` | List all conversations for active session |
| `GET` | `/api/v1/conversations/{id}` | Get conversation details and message history |
| `PUT` | `/api/v1/conversations/{id}/title` | Rename conversation |
| `DELETE` | `/api/v1/conversations/{id}` | Delete conversation and associated messages |
| `POST` | `/api/v1/chat` | Send a chat message (evaluates safety, RAG, emotion) |
| `GET` | `/api/v1/chat/provider-status` | Check Gemini model status and capabilities |
| `POST` | `/api/v1/documents/upload` | Upload & index PDF, DOCX, or TXT for RAG |
| `GET` | `/api/v1/documents` | List uploaded documents for session |
| `DELETE` | `/api/v1/documents/{id}` | Delete document and purge vector chunks |
| `POST` | `/api/v1/multimodal/image` | Process image upload with Gemini Vision |
| `POST` | `/api/v1/multimodal/audio` | Transcribe voice audio and generate reply |
| `POST` | `/api/v1/multimodal/tts` | Convert text response to spoken MP3 audio |
| `GET` | `/api/v1/multimodal/audio-file/{file}` | Stream generated speech audio |

---

## 6. RAG (Retrieval-Augmented Generation) Architecture

1. **Document Validation**: Files are checked for authorized extensions (`.pdf`, `.docx`, `.txt`) and validated against magic byte signatures.
2. **Text Chunking**: Content is split using `RecursiveCharacterTextSplitter` (`chunk_size=800`, `chunk_overlap=150`) with metadata tagging (`filename`, `page_number`, `chunk_index`).
3. **Session-Isolated Vectors**: Chunks are embedded and stored in a session-keyed vector store (`rag_session_{session_id}`). Documents belonging to one session are completely invisible to other sessions.
4. **Context Augmentation**: Retrieved chunks are wrapped inside XML tags (`<retrieved_documents>`) and tagged as **untrusted data**. Strict instructions prevent malicious instructions within documents from overriding system directives.
5. **Exact Citations**: Responses include verifiable citations indicating filename, page number, and similarity score.

---

## 7. Emotional Support & Crisis Safety Protocol

NEXORA AI adopts a patient, non-judgmental, empathetic persona while enforcing strict ethical boundaries:
- **Non-Clinical Boundary**: Clearly communicates: *"I am an AI companion, not a licensed mental health professional or physician."* Never diagnoses conditions or recommends drugs.
- **Coping Techniques**: Suggests structured box breathing (4-4-4) and 5-4-3-2-1 sensory grounding when anxiety or overwhelm is detected.
- **Dedicated Crisis Intervention**: Dual-layer detection immediately intercepts thoughts of suicide, self-harm, or violence, bypassing regular generation and displaying verified 24/7 helplines in India:
  - **Tele-MANAS (Govt. of India)**: `14416` or `1800-891-4416` (24/7, Toll-Free, Multilingual)
  - **KIRAN Helpline**: `1800-599-0019`
  - **AASRA**: `+91-9820466726`
  - **National Emergency Assistance**: `112`
  - All crisis triggers automatically log a `critical` event to the `safety_events` table for auditability.

---

## 8. Running the Automated Test Suite

The project includes 39 unit and integration tests covering all 6 functional phases:

```bash
.\.venv\Scripts\python.exe -m pytest tests/ -v
```

Test Breakdown:
- `tests/test_foundation.py`: Config loading, database connectivity, ORM cascades, health checks (6 tests).
- `tests/test_chat.py`: Multi-turn chat, prompt templates, conversation lifecycle, session isolation (7 tests).
- `tests/test_rag.py`: PDF/DOCX/TXT extraction, text splitting, vector search, RAG citations (7 tests).
- `tests/test_multimodal.py`: Pillow image validation, vision analyzer, STT audio, TTS speech generation (7 tests).
- `tests/test_emotional_support.py`: Emotion classification, coping guides, crisis detection, Indian helplines (5 tests).
- `tests/test_security.py`: File magic bytes, prompt injection shields, content moderation, disguised file rejection (7 tests).

---

## 9. Future Enhancement Roadmap

1. **User Authentication & RBAC**: Integrate JWT / OAuth2 authentication with multi-tenant organization support.
2. **Streaming WebSocket Responses**: Implement WebSocket streaming for word-by-word token generation in Streamlit.
3. **Advanced RAG Reranking**: Incorporate Cohere or FlashRank cross-encoder rerankers for higher precision chunk retrieval.
4. **Full-Duplex Voice Chat**: Add real-time bidirectional WebRTC audio streaming using the Gemini Live API.
