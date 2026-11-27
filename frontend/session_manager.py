import uuid
import os
from pathlib import Path
import requests
import streamlit as st
from typing import Dict, Any, List, Optional
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent

# Explicitly load .env using python-dotenv with override
load_dotenv(dotenv_path=str(BASE_DIR / ".env"), override=True)

DEFAULT_BACKEND_URL = "http://127.0.0.1:8000/api/v1"

def init_session():
    """Initializes Streamlit session state keys if not already present."""
    if "session_id" not in st.session_state:
        st.session_state.session_id = str(uuid.uuid4())
    if "current_conversation_id" not in st.session_state:
        st.session_state.current_conversation_id = None
    if "messages" not in st.session_state:
        st.session_state.messages = []
    if "conversations" not in st.session_state:
        st.session_state.conversations = []
    if "documents" not in st.session_state:
        st.session_state.documents = []
    if "backend_status" not in st.session_state:
        st.session_state.backend_status = "checking"
    if "db_status" not in st.session_state:
        st.session_state.db_status = "unknown"
    if "ai_status" not in st.session_state:
        st.session_state.ai_status = {}
    if "tone_preference" not in st.session_state:
        st.session_state.tone_preference = "empathetic"
    if "audio_enabled" not in st.session_state:
        st.session_state.audio_enabled = False
    if "is_loading" not in st.session_state:
        st.session_state.is_loading = False

def check_backend_health(base_url: str = DEFAULT_BACKEND_URL) -> Dict[str, Any]:
    """Queries backend health, DB readiness, and AI provider status."""
    # Always reload .env to pick up any updated GEMINI_API_KEY
    load_dotenv(dotenv_path=str(BASE_DIR / ".env"), override=True)
    local_gemini_key = os.environ.get("GEMINI_API_KEY", "").strip()
    has_local_key = bool(local_gemini_key and len(local_gemini_key) > 5)

    status_info = {
        "api_online": False,
        "db_online": False,
        "version": "1.0.0",
        "ai_ready": has_local_key,
        "ai_model": os.environ.get("GEMINI_MODEL", "gemini-2.5-flash"),
        "error": None
    }
    try:
        res = requests.get(f"{base_url}/health", timeout=3)
        if res.status_code == 200:
            data = res.json()
            status_info["api_online"] = True
            status_info["version"] = data.get("version", "1.0.0")
        
        db_res = requests.get(f"{base_url}/db-check", timeout=3)
        if db_res.status_code == 200:
            status_info["db_online"] = True

        ai_res = requests.get(f"{base_url}/chat/provider-status", timeout=3)
        if ai_res.status_code == 200:
            ai_data = ai_res.json()
            backend_configured = ai_data.get("configured", False)
            status_info["ai_ready"] = backend_configured or has_local_key
            status_info["ai_model"] = ai_data.get("model", status_info["ai_model"])
    except Exception as e:
        status_info["error"] = str(e)
    return status_info

def fetch_conversations(session_id: str, base_url: str = DEFAULT_BACKEND_URL) -> List[Dict[str, Any]]:
    """Fetches all conversations for the active session."""
    try:
        res = requests.get(f"{base_url}/conversations", params={"session_id": session_id}, timeout=5)
        if res.status_code == 200:
            return res.json()
    except Exception:
        pass
    return []

def create_new_conversation(session_id: str, title: str = "New Conversation", base_url: str = DEFAULT_BACKEND_URL) -> Optional[Dict[str, Any]]:
    """Creates a new conversation via the backend API."""
    try:
        res = requests.post(
            f"{base_url}/conversations",
            json={"session_id": session_id, "title": title},
            timeout=5
        )
        if res.status_code == 201:
            return res.json()
    except Exception:
        pass
    return None

def load_conversation(conversation_id: str, session_id: str, base_url: str = DEFAULT_BACKEND_URL) -> Optional[Dict[str, Any]]:
    """Loads a conversation and its messages from the backend."""
    try:
        res = requests.get(f"{base_url}/conversations/{conversation_id}", params={"session_id": session_id}, timeout=5)
        if res.status_code == 200:
            return res.json()
    except Exception:
        pass
    return None

def delete_conversation(conversation_id: str, session_id: str, base_url: str = DEFAULT_BACKEND_URL) -> bool:
    """Deletes a conversation via the backend API."""
    try:
        res = requests.delete(f"{base_url}/conversations/{conversation_id}", params={"session_id": session_id}, timeout=5)
        return res.status_code == 200
    except Exception:
        return False

def send_chat_message(
    session_id: str,
    conversation_id: Optional[str],
    message: str,
    tone: str = "empathetic",
    base_url: str = DEFAULT_BACKEND_URL
) -> Optional[Dict[str, Any]]:
    """Sends a message to the backend chat API and receives the generated response."""
    payload = {
        "session_id": session_id,
        "conversation_id": conversation_id,
        "message": message,
        "tone": tone,
        "modality": "text"
    }
    try:
        res = requests.post(f"{base_url}/chat", json=payload, timeout=30)
        if res.status_code == 200:
            return res.json()
    except Exception as e:
        return {"error": str(e)}
    return None

def fetch_documents(session_id: str, base_url: str = DEFAULT_BACKEND_URL) -> List[Dict[str, Any]]:
    """Fetches all documents indexed for the session."""
    try:
        res = requests.get(f"{base_url}/documents", params={"session_id": session_id}, timeout=5)
        if res.status_code == 200:
            return res.json()
    except Exception:
        pass
    return []

def upload_document(session_id: str, uploaded_file, base_url: str = DEFAULT_BACKEND_URL) -> Optional[Dict[str, Any]]:
    """Uploads a document file to the backend RAG pipeline."""
    try:
        files = {"file": (uploaded_file.name, uploaded_file.getvalue(), uploaded_file.type)}
        data = {"session_id": session_id}
        res = requests.post(f"{base_url}/documents/upload", files=files, data=data, timeout=30)
        if res.status_code == 201:
            return res.json()
    except Exception as e:
        return {"error": str(e)}
    return None

def delete_document_api(session_id: str, document_id: str, base_url: str = DEFAULT_BACKEND_URL) -> bool:
    """Deletes an indexed document."""
    try:
        res = requests.delete(f"{base_url}/documents/{document_id}", params={"session_id": session_id}, timeout=5)
        return res.status_code == 200
    except Exception:
        return False

def send_image_message(
    session_id: str,
    conversation_id: Optional[str],
    image_file,
    prompt: str = "Please describe and analyze this image in detail.",
    tone: str = "empathetic",
    enable_tts: bool = False,
    base_url: str = DEFAULT_BACKEND_URL
) -> Optional[Dict[str, Any]]:
    """Sends an image to the backend Vision endpoint."""
    try:
        files = {"file": (image_file.name, image_file.getvalue(), image_file.type)}
        data = {
            "session_id": session_id,
            "conversation_id": conversation_id or "",
            "prompt": prompt,
            "tone": tone,
            "enable_tts": str(enable_tts).lower()
        }
        res = requests.post(f"{base_url}/multimodal/image", files=files, data=data, timeout=45)
        if res.status_code == 200:
            return res.json()
        return {"error": f"Status {res.status_code}: {res.text}"}
    except Exception as e:
        return {"error": str(e)}

def send_audio_message(
    session_id: str,
    conversation_id: Optional[str],
    audio_file,
    tone: str = "empathetic",
    enable_tts: bool = False,
    base_url: str = DEFAULT_BACKEND_URL
) -> Optional[Dict[str, Any]]:
    """Sends audio bytes to backend for speech-to-text and AI response."""
    try:
        mime = audio_file.type or "audio/wav"
        files = {"file": (audio_file.name, audio_file.getvalue(), mime)}
        data = {
            "session_id": session_id,
            "conversation_id": conversation_id or "",
            "tone": tone,
            "enable_tts": str(enable_tts).lower()
        }
        res = requests.post(f"{base_url}/multimodal/audio", files=files, data=data, timeout=45)
        if res.status_code == 200:
            return res.json()
        return {"error": f"Status {res.status_code}: {res.text}"}
    except Exception as e:
        return {"error": str(e)}
