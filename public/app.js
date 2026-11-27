let currentConversationId = null;
const sessionId = "web_session_" + Math.random().toString(36).substring(2, 10);

// Check API Health on load via relative API endpoint
async function checkHealth() {
  const endpoints = ['/api/health', '/health', '/api', '/api/v1/health', '/api/chat/provider-status'];
  for (const ep of endpoints) {
    try {
      const res = await fetch(ep);
      if (res.ok) {
        document.getElementById('statusPill').className = 'status-indicator online';
        document.getElementById('statusText').innerText = 'API Online';
        return true;
      }
    } catch (e) {}
  }
  document.getElementById('statusPill').className = 'status-indicator offline';
  document.getElementById('statusText').innerText = 'Connecting...';
  return false;
}

function handleKeyDown(event) {
  if (event.key === 'Enter' && !event.shiftKey) {
    event.preventDefault();
    document.getElementById('chatForm').dispatchEvent(new Event('submit'));
  }
}

function sendQuickPrompt(promptText) {
  const input = document.getElementById('chatInput');
  input.value = promptText;
  document.getElementById('chatForm').dispatchEvent(new Event('submit'));
}

function appendMessage(role, content) {
  const welcome = document.getElementById('welcomeBox');
  if (welcome) welcome.style.display = 'none';

  const container = document.getElementById('messagesContainer');
  const msgEl = document.createElement('div');
  msgEl.className = `message ${role}`;

  const bubble = document.createElement('div');
  bubble.className = 'message-bubble';
  bubble.innerText = content;

  msgEl.appendChild(bubble);
  container.appendChild(msgEl);
  container.scrollTop = container.scrollHeight;
  return bubble;
}

async function handleChatSubmit(event) {
  event.preventDefault();
  const input = document.getElementById('chatInput');
  const text = input.value.trim();
  if (!text) return;

  input.value = '';
  appendMessage('user', text);

  const tone = document.getElementById('toneSelect').value;
  const enableAudio = document.getElementById('ttsCheckbox').checked;

  const aiBubble = appendMessage('assistant', 'NEXORA is reflecting...');
  const sendBtn = document.getElementById('sendBtn');
  sendBtn.disabled = true;

  try {
    const payload = {
      session_id: sessionId,
      conversation_id: currentConversationId,
      message: text,
      tone: tone,
      enable_tts: enableAudio
    };

    // POST to FastAPI serverless endpoint using relative path
    let res = await fetch('/api/chat', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload)
    });

    if (!res.ok) {
      res = await fetch('/api/v1/chat', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(payload)
      });
    }

    if (!res.ok) {
      res = await fetch('/chat', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(payload)
      });
    }

    if (!res.ok) {
      const errData = await res.json().catch(() => ({}));
      throw new Error(errData.details || errData.message || errData.error || `Server responded with ${res.status}`);
    }

    const data = await res.json();
    currentConversationId = data.conversation_id;
    aiBubble.innerText = data.assistant_message.content;

    // Check for audio
    const meta = data.assistant_message.metadata_payload;
    if (meta && meta.audio_reply && meta.audio_reply.media_url) {
      const audio = new Audio(meta.audio_reply.media_url);
      audio.play().catch(() => {});
    }
  } catch (err) {
    aiBubble.innerText = `⚠️ Error: ${err.message || 'Could not connect to backend service.'}`;
  } finally {
    sendBtn.disabled = false;
  }
}

window.addEventListener('DOMContentLoaded', () => {
  checkHealth().then(ok => {
    if (!ok) {
      const timer = setInterval(async () => {
        const connected = await checkHealth();
        if (connected) clearInterval(timer);
      }, 3000);
    }
  });
  const input = document.getElementById('chatInput');
  if (input) input.focus();
});
