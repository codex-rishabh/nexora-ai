import streamlit as st
from pathlib import Path
from dotenv import load_dotenv

# Ensure .env is loaded into environment variables
BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(str(BASE_DIR / ".env"), override=True)

from frontend.session_manager import (
    init_session,
    check_backend_health,
    fetch_conversations,
    create_new_conversation,
    load_conversation,
    delete_conversation,
    send_chat_message,
    fetch_documents,
    upload_document,
    delete_document_api,
    send_image_message,
    send_audio_message
)
from frontend.components import render_custom_css, render_sidebar_header, render_cursor_animation

# Streamlit Page Configuration
st.set_page_config(
    page_title="NEXORA AI – Multimodal Companion",
    page_icon="✨",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Render global custom CSS & interactive cursor animations
render_custom_css()
render_cursor_animation()

# Initialize session state
init_session()

# Check Backend & Database Health
health = check_backend_health()

# Refresh lists if backend is online
if health["api_online"]:
    st.session_state.conversations = fetch_conversations(st.session_state.session_id)
    st.session_state.documents = fetch_documents(st.session_state.session_id)
else:
    st.session_state.documents = []

# Render Sidebar Header
render_sidebar_header(
    api_online=health["api_online"],
    db_online=health["db_online"],
    ai_ready=health["ai_ready"],
    ai_model=health["ai_model"]
)

with st.sidebar:
    c_btn1, c_btn2 = st.columns([0.7, 0.3])
    with c_btn1:
        if st.button("➕ New Chat", use_container_width=True, type="primary"):
            new_conv = create_new_conversation(st.session_state.session_id)
            if new_conv:
                st.session_state.current_conversation_id = new_conv["id"]
                st.session_state.messages = []
                st.rerun()
    with c_btn2:
        if st.button("🔄", help="Refresh API & Gemini Status", use_container_width=True):
            st.rerun()

    st.subheader("Conversations")
    if not st.session_state.conversations:
        st.caption("No conversations yet. Start a new chat below.")
    else:
        for conv in st.session_state.conversations:
            col_a, col_b = st.columns([0.8, 0.2])
            with col_a:
                is_active = (conv["id"] == st.session_state.current_conversation_id)
                btn_label = f"💬 {conv.get('title', 'Chat')}"
                if is_active:
                    btn_label = f"👉 {conv.get('title', 'Chat')}"
                if st.button(btn_label, key=f"conv_{conv['id']}", use_container_width=True):
                    st.session_state.current_conversation_id = conv["id"]
                    detail = load_conversation(conv["id"], st.session_state.session_id)
                    if detail:
                        st.session_state.messages = detail.get("messages", [])
                    st.rerun()
            with col_b:
                if st.button("🗑️", key=f"del_{conv['id']}", help="Delete conversation"):
                    delete_conversation(conv["id"], st.session_state.session_id)
                    if st.session_state.current_conversation_id == conv["id"]:
                        st.session_state.current_conversation_id = None
                        st.session_state.messages = []
                    st.rerun()

    st.markdown("<hr style='margin: 16px 0; opacity: 0.2;'/>", unsafe_allow_html=True)
    
    # Document Management Section (RAG)
    st.subheader("📁 Documents (RAG Grounding)")
    uploaded_file = st.file_uploader(
        "Upload PDF, DOCX, or TXT",
        type=["pdf", "docx", "txt"],
        key="doc_uploader"
    )
    if uploaded_file and st.button("Index Document", use_container_width=True):
        with st.spinner("Processing & indexing into vector store..."):
            res = upload_document(st.session_state.session_id, uploaded_file)
            if res and res.get("success"):
                st.success(f"Indexed {uploaded_file.name} successfully!")
                st.rerun()
            else:
                st.error(f"Failed to index document: {res.get('error', 'Unknown error')}")

    if st.session_state.documents:
        st.caption(f"Indexed documents ({len(st.session_state.documents)}):")
        for doc in st.session_state.documents:
            c1, c2 = st.columns([0.8, 0.2])
            with c1:
                st.write(f"📄 **{doc['filename']}** ({doc['chunk_count']} chunks)")
            with c2:
                if st.button("🗑️", key=f"doc_del_{doc['id']}", help="Delete document"):
                    delete_document_api(st.session_state.session_id, doc["id"])
                    st.rerun()
    else:
        st.caption("No documents uploaded yet.")

    st.markdown("<hr style='margin: 16px 0; opacity: 0.2;'/>", unsafe_allow_html=True)
    
    # Settings & Preferences
    st.subheader("⚙️ Settings")
    st.session_state.tone_preference = st.selectbox(
        "AI Persona Tone",
        options=["empathetic", "concise", "detailed"],
        index=0
    )
    st.session_state.audio_enabled = st.toggle("Audio / Voice Response (TTS)", value=st.session_state.audio_enabled)
    
    if st.button("Clear Chat View", use_container_width=True):
        st.session_state.messages = []
        st.rerun()

# Main Chat View
st.markdown("### ✨ Welcome to NEXORA AI")
st.caption("Your empathetic multimodal AI assistant with grounded document retrieval.")

if not health["api_online"]:
    st.warning(
        "⚠️ **FastAPI Backend is currently not reachable on `http://127.0.0.1:8000`.**\n\n"
        "Start the backend server using: `python app.py --backend`"
    )

# Welcome State when no messages exist
if not st.session_state.messages:
    st.markdown("""
        <div class="welcome-card">
            <h4>👋 How can I support you today?</h4>
            <p style="color: #64748B; margin-bottom: 12px;">
                I can help you review documents, analyze photos and images, listen to your thoughts with empathy, or assist with daily tasks.
            </p>
        </div>
    """, unsafe_allow_html=True)
    
    col1, col2, col3 = st.columns(3)
    with col1:
        if st.button("📄 How can you help with documents?"):
            prompt_text = "How can you help me analyze my documents?"
            res = send_chat_message(
                session_id=st.session_state.session_id,
                conversation_id=st.session_state.current_conversation_id,
                message=prompt_text,
                tone=st.session_state.tone_preference
            )
            if res and "conversation_id" in res:
                st.session_state.current_conversation_id = res["conversation_id"]
                st.session_state.messages.append(res["user_message"])
                st.session_state.messages.append(res["assistant_message"])
                st.rerun()
    with col2:
        if st.button("🌸 Practice a calming breathing exercise"):
            prompt_text = "Can you guide me through a calming breathing exercise?"
            res = send_chat_message(
                session_id=st.session_state.session_id,
                conversation_id=st.session_state.current_conversation_id,
                message=prompt_text,
                tone=st.session_state.tone_preference
            )
            if res and "conversation_id" in res:
                st.session_state.current_conversation_id = res["conversation_id"]
                st.session_state.messages.append(res["user_message"])
                st.session_state.messages.append(res["assistant_message"])
                st.rerun()
    with col3:
        if st.button("🖼️ Analyze an image or diagram"):
            prompt_text = "What kinds of visual and multimodal analysis can you perform?"
            res = send_chat_message(
                session_id=st.session_state.session_id,
                conversation_id=st.session_state.current_conversation_id,
                message=prompt_text,
                tone=st.session_state.tone_preference
            )
            if res and "conversation_id" in res:
                st.session_state.current_conversation_id = res["conversation_id"]
                st.session_state.messages.append(res["user_message"])
                st.session_state.messages.append(res["assistant_message"])
                st.rerun()

# Display Chat Messages
for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        st.write(msg["content"])
        
        # Audio playback if present
        meta = msg.get("metadata_payload") or {}
        audio_info = meta.get("audio_reply")
        if audio_info and "media_url" in audio_info:
            audio_full_url = f"http://127.0.0.1:8000{audio_info['media_url']}"
            st.audio(audio_full_url)

        # Crisis Intervention Banner if triggered
        if meta.get("is_crisis"):
            st.warning("🚨 **Emergency Helpline Quick Dial:**\n\n- **Tele-MANAS (24/7 National Mental Health)**: [14416](tel:14416) / [1800-891-4416](tel:18008914416)\n- **KIRAN Helpline**: [1800-599-0019](tel:18005990019)\n- **AASRA Suicide Support**: [+91-9820466726](tel:+919820466726)\n- **National Emergency**: [112](tel:112)")
        
        # Render citations if present in metadata
        citations = meta.get("citations") or []
        if citations:
            with st.expander(f"📚 Grounded Sources ({len(citations)} citations)", expanded=False):
                for cit in citations:
                    st.markdown(
                        f"- **{cit['filename']}** (Page {cit.get('page_number', 1)}) — *Relevance: {round(cit.get('similarity', 0)*100, 1)}%*\n"
                        f"  > *\"{cit.get('excerpt', '')}\"*"
                    )

# Multimodal Input Expanders
with st.expander("📎 Multimodal Attachments (Image & Audio)", expanded=False):
    tab_img, tab_audio = st.tabs(["🖼️ Image (Vision)", "🎙️ Voice Audio (STT)"])
    
    with tab_img:
        img_upload = st.file_uploader("Upload Image (JPG, PNG, WEBP)", type=["jpg", "jpeg", "png", "webp"], key="img_uploader")
        img_prompt = st.text_input("Question about this image:", value="Please describe and analyze this image in detail.", key="img_prompt_input")
        if img_upload and st.button("Send Image to NEXORA", type="primary"):
            with st.spinner("Analyzing image with Gemini Vision..."):
                res = send_image_message(
                    session_id=st.session_state.session_id,
                    conversation_id=st.session_state.current_conversation_id,
                    image_file=img_upload,
                    prompt=img_prompt,
                    tone=st.session_state.tone_preference,
                    enable_tts=st.session_state.audio_enabled
                )
                if res and "assistant_message" in res:
                    st.session_state.current_conversation_id = res["conversation_id"]
                    st.session_state.messages.append(res["user_message"])
                    st.session_state.messages.append(res["assistant_message"])
                    st.rerun()
                elif res and "error" in res:
                    st.error(f"Image analysis error: {res['error']}")

    with tab_audio:
        audio_upload = st.file_uploader("Upload Audio Note (WAV, MP3, OGG, WebM)", type=["wav", "mp3", "ogg", "webm"], key="audio_uploader")
        if audio_upload and st.button("Transcribe & Chat with Voice", type="primary"):
            with st.spinner("Transcribing audio and generating response..."):
                res = send_audio_message(
                    session_id=st.session_state.session_id,
                    conversation_id=st.session_state.current_conversation_id,
                    audio_file=audio_upload,
                    tone=st.session_state.tone_preference,
                    enable_tts=st.session_state.audio_enabled
                )
                if res and "assistant_message" in res:
                    st.session_state.current_conversation_id = res["conversation_id"]
                    st.session_state.messages.append(res["user_message"])
                    st.session_state.messages.append(res["assistant_message"])
                    st.rerun()
                elif res and "error" in res:
                    st.error(f"Audio processing error: {res['error']}")

# Standard Text Chat Input Area
prompt = st.chat_input("Type your message here or ask anything...")
if prompt:
    # Optimistic display
    st.session_state.messages.append({"role": "user", "content": prompt})
    
    with st.spinner("NEXORA is reflecting..."):
        res = send_chat_message(
            session_id=st.session_state.session_id,
            conversation_id=st.session_state.current_conversation_id,
            message=prompt,
            tone=st.session_state.tone_preference
        )
    
    if res and "assistant_message" in res:
        st.session_state.current_conversation_id = res["conversation_id"]
        st.session_state.messages.append(res["assistant_message"])
        st.rerun()
    elif res and "error" in res:
        st.error(f"Error communicating with backend: {res['error']}")
    else:
        st.error("Could not obtain a response from the AI backend. Please verify that the backend is active.")
