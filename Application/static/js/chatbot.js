/* chatbot.js — Citizen self-service chat widget for GrievAI */
'use strict';

// ── State ─────────────────────────────────────────────────────────────────────
let chatOpen      = false;
let chatHistory   = [];   // [{role:'user'|'bot', text:'...'}]
const GREETINGS   = [
  "Hi! I'm GrievAI Assistant. I can help you track your complaint or answer questions about government services.",
  "You can share your Complaint ID (e.g. CMP2026-1234) to check status, or ask me about railways, banking, tax, health, police, or housing.",
];

// ── Render helpers ────────────────────────────────────────────────────────────
function chatRenderMessage(role, text) {
  const log = document.getElementById('chat-log');
  if (!log) return;

  const wrap = document.createElement('div');
  wrap.className = role === 'user' ? 'chat-msg user' : 'chat-msg bot';

  // Simple markdown: **bold**, *italic*, bullet lines
  let html = text
    .replace(/\*\*(.+?)\*\*/g, '<strong>$1</strong>')
    .replace(/\*(.+?)\*/g, '<em>$1</em>')
    .replace(/^- (.+)$/gm, '<li>$1</li>')
    .replace(/(<li>.*<\/li>)/s, '<ul>$1</ul>')
    .replace(/\n/g, '<br>');

  wrap.innerHTML = `
    ${role === 'bot' ? '<span class="chat-avatar"><i class="fa-solid fa-robot"></i></span>' : ''}
    <div class="chat-bubble">${html}</div>
    ${role === 'user' ? '<span class="chat-avatar user-av"><i class="fa-solid fa-user"></i></span>' : ''}
  `;
  log.appendChild(wrap);
  log.scrollTop = log.scrollHeight;
  chatHistory.push({ role, text });
}

function chatShowTyping() {
  const log = document.getElementById('chat-log');
  if (!log) return;
  const el  = document.createElement('div');
  el.className = 'chat-msg bot typing-indicator';
  el.id        = 'chat-typing';
  el.innerHTML = `
    <span class="chat-avatar"><i class="fa-solid fa-robot"></i></span>
    <div class="chat-bubble"><span></span><span></span><span></span></div>
  `;
  log.appendChild(el);
  log.scrollTop = log.scrollHeight;
}

function chatHideTyping() {
  document.getElementById('chat-typing')?.remove();
}

// ── Send message ──────────────────────────────────────────────────────────────
async function chatSend() {
  const input = document.getElementById('chat-input');
  if (!input) return;
  const msg = input.value.trim();
  if (!msg) return;

  input.value = '';
  chatRenderMessage('user', msg);
  chatShowTyping();

  // Disable input while waiting
  input.disabled = true;
  document.getElementById('chat-send-btn').disabled = true;

  try {
    const res  = await fetch('/chat', {
      method : 'POST',
      headers: { 'Content-Type': 'application/json' },
      body   : JSON.stringify({ message: msg }),
    });
    const data = await res.json();
    chatHideTyping();

    if (data.error) {
      chatRenderMessage('bot', 'Sorry, something went wrong. Please try again.');
    } else {
      chatRenderMessage('bot', data.reply);
    }
  } catch (err) {
    chatHideTyping();
    chatRenderMessage('bot', 'Network error. Please check your connection and try again.');
  } finally {
    input.disabled = false;
    document.getElementById('chat-send-btn').disabled = false;
    input.focus();
  }
}

// ── Suggestion chips ──────────────────────────────────────────────────────────
function chatSuggest(text) {
  const input = document.getElementById('chat-input');
  if (input) { input.value = text; chatSend(); }
}

// ── Open / Close ──────────────────────────────────────────────────────────────
function chatToggle() {
  chatOpen = !chatOpen;
  const window_ = document.getElementById('chat-window');
  const bubble  = document.getElementById('chat-bubble');
  const badge   = document.getElementById('chat-badge');

  if (chatOpen) {
    window_.classList.add('open');
    bubble.classList.add('active');
    if (badge) badge.style.display = 'none';

    // Show greeting on first open
    if (chatHistory.length === 0) {
      setTimeout(() => {
        chatShowTyping();
        setTimeout(() => {
          chatHideTyping();
          chatRenderMessage('bot', GREETINGS[0]);
          setTimeout(() => chatRenderMessage('bot', GREETINGS[1]), 600);
        }, 800);
      }, 200);
    }

    setTimeout(() => document.getElementById('chat-input')?.focus(), 300);
  } else {
    window_.classList.remove('open');
    bubble.classList.remove('active');
  }
}

function chatClose() {
  chatOpen = false;
  document.getElementById('chat-window').classList.remove('open');
  document.getElementById('chat-bubble').classList.remove('active');
}

// ── Inject widget HTML + CSS ──────────────────────────────────────────────────
function chatInject() {
  // CSS
  const style = document.createElement('style');
  style.textContent = `
    /* ── Chat bubble ── */
    #chat-bubble {
      position: fixed; bottom: 24px; right: 24px; z-index: 9999;
      width: 56px; height: 56px; border-radius: 50%;
      background: linear-gradient(135deg, #0ea5e9, #14b8a6);
      color: white; display: flex; align-items: center; justify-content: center;
      cursor: pointer; box-shadow: 0 4px 20px rgba(14,165,233,0.45);
      transition: transform 0.2s, box-shadow 0.2s;
      border: none; outline: none;
    }
    #chat-bubble:hover { transform: scale(1.08); box-shadow: 0 6px 28px rgba(14,165,233,0.55); }
    #chat-bubble.active { background: linear-gradient(135deg, #0284c7, #0f766e); }
    #chat-bubble i { font-size: 1.3rem; transition: transform 0.3s; }
    #chat-bubble.active i { transform: rotate(90deg); }

    #chat-badge {
      position: absolute; top: -4px; right: -4px;
      background: #ef4444; color: white; border-radius: 50%;
      width: 18px; height: 18px; font-size: 0.65rem; font-weight: 700;
      display: flex; align-items: center; justify-content: center;
      border: 2px solid white;
    }

    /* ── Chat window ── */
    #chat-window {
      position: fixed; bottom: 92px; right: 24px; z-index: 9998;
      width: 360px; max-height: 520px;
      background: white; border-radius: 16px;
      box-shadow: 0 20px 60px rgba(0,0,0,0.15), 0 4px 20px rgba(14,165,233,0.1);
      border: 1px solid #E2E8F0;
      display: flex; flex-direction: column;
      transform: translateY(20px) scale(0.95); opacity: 0; pointer-events: none;
      transition: all 0.25s cubic-bezier(0.34, 1.56, 0.64, 1);
    }
    #chat-window.open { transform: translateY(0) scale(1); opacity: 1; pointer-events: all; }

    @media (max-width: 480px) {
      #chat-window { width: calc(100vw - 24px); right: 12px; bottom: 80px; }
      #chat-bubble { bottom: 16px; right: 16px; }
    }

    /* ── Header ── */
    .chat-header {
      background: linear-gradient(135deg, #0ea5e9, #14b8a6);
      color: white; padding: 0.875rem 1rem;
      border-radius: 16px 16px 0 0;
      display: flex; align-items: center; gap: 0.75rem;
    }
    .chat-header-icon {
      width: 36px; height: 36px; border-radius: 10px;
      background: rgba(255,255,255,0.2);
      display: flex; align-items: center; justify-content: center;
      font-size: 1rem;
    }
    .chat-header-title { font-weight: 700; font-size: 0.9rem; }
    .chat-header-sub { font-size: 0.72rem; opacity: 0.85; }
    .chat-header-close {
      margin-left: auto; background: rgba(255,255,255,0.15);
      border: none; color: white; width: 28px; height: 28px;
      border-radius: 50%; cursor: pointer; display: flex;
      align-items: center; justify-content: center; font-size: 0.8rem;
      transition: background 0.2s;
    }
    .chat-header-close:hover { background: rgba(255,255,255,0.3); }

    /* ── Suggestion chips ── */
    .chat-chips {
      padding: 0.625rem 0.875rem 0;
      display: flex; gap: 0.4rem; flex-wrap: wrap;
    }
    .chat-chip {
      background: #EFF6FF; color: #1D4ED8;
      border: 1px solid #BFDBFE; border-radius: 50px;
      padding: 0.25rem 0.7rem; font-size: 0.72rem; font-weight: 600;
      cursor: pointer; transition: all 0.15s; white-space: nowrap;
    }
    .chat-chip:hover { background: #DBEAFE; }

    /* ── Message log ── */
    #chat-log {
      flex: 1; overflow-y: auto; padding: 0.875rem;
      display: flex; flex-direction: column; gap: 0.75rem;
      max-height: 300px;
      scrollbar-width: thin; scrollbar-color: #E2E8F0 transparent;
    }
    #chat-log::-webkit-scrollbar { width: 4px; }
    #chat-log::-webkit-scrollbar-thumb { background: #E2E8F0; border-radius: 4px; }

    /* ── Messages ── */
    .chat-msg { display: flex; align-items: flex-end; gap: 0.5rem; }
    .chat-msg.user { flex-direction: row-reverse; }

    .chat-avatar {
      width: 28px; height: 28px; border-radius: 50%; flex-shrink: 0;
      background: linear-gradient(135deg, #0ea5e9, #14b8a6);
      color: white; display: flex; align-items: center; justify-content: center;
      font-size: 0.7rem;
    }
    .chat-avatar.user-av { background: linear-gradient(135deg, #8b5cf6, #6366f1); }

    .chat-bubble {
      max-width: 75%; padding: 0.6rem 0.875rem;
      border-radius: 14px 14px 14px 4px;
      font-size: 0.82rem; line-height: 1.6;
      background: #F1F5F9; color: #1E293B;
    }
    .chat-msg.user .chat-bubble {
      background: linear-gradient(135deg, #0ea5e9, #14b8a6);
      color: white; border-radius: 14px 14px 4px 14px;
    }
    .chat-bubble ul { margin: 0.25rem 0 0 1rem; padding: 0; }
    .chat-bubble li { margin-bottom: 0.15rem; }
    .chat-bubble em { font-style: normal; font-size: 0.75rem; opacity: 0.75; }

    /* ── Typing indicator ── */
    .typing-indicator .chat-bubble {
      padding: 0.6rem 1rem; display: flex; gap: 4px; align-items: center;
    }
    .typing-indicator .chat-bubble span {
      width: 7px; height: 7px; border-radius: 50%;
      background: #94A3B8; display: inline-block;
      animation: typing-bounce 1.2s infinite;
    }
    .typing-indicator .chat-bubble span:nth-child(2) { animation-delay: 0.2s; }
    .typing-indicator .chat-bubble span:nth-child(3) { animation-delay: 0.4s; }
    @keyframes typing-bounce {
      0%, 60%, 100% { transform: translateY(0); }
      30% { transform: translateY(-6px); }
    }

    /* ── Input area ── */
    .chat-input-area {
      padding: 0.75rem; border-top: 1px solid #F1F5F9;
      display: flex; gap: 0.5rem; align-items: center;
    }
    #chat-input {
      flex: 1; border: 1px solid #E2E8F0; border-radius: 22px;
      padding: 0.55rem 1rem; font-size: 0.83rem; outline: none;
      transition: border-color 0.2s; font-family: inherit;
    }
    #chat-input:focus { border-color: #0ea5e9; }
    #chat-send-btn {
      width: 36px; height: 36px; border-radius: 50%; flex-shrink: 0;
      background: linear-gradient(135deg, #0ea5e9, #14b8a6);
      border: none; color: white; cursor: pointer;
      display: flex; align-items: center; justify-content: center;
      font-size: 0.85rem; transition: transform 0.15s, opacity 0.15s;
    }
    #chat-send-btn:hover { transform: scale(1.1); }
    #chat-send-btn:disabled { opacity: 0.5; cursor: not-allowed; transform: none; }
  `;
  document.head.appendChild(style);

  // HTML
  const widget = document.createElement('div');
  widget.innerHTML = `
    <!-- Chat bubble button -->
    <button id="chat-bubble" onclick="chatToggle()" aria-label="Open chat assistant">
      <i class="fa-solid fa-comments"></i>
      <span id="chat-badge">1</span>
    </button>

    <!-- Chat window -->
    <div id="chat-window" role="dialog" aria-label="GrievAI Chat Assistant">
      <div class="chat-header">
        <div class="chat-header-icon"><i class="fa-solid fa-robot"></i></div>
        <div>
          <div class="chat-header-title">GrievAI Assistant</div>
          <div class="chat-header-sub">Ask about your complaint or government services</div>
        </div>
        <button class="chat-header-close" onclick="chatClose()" aria-label="Close chat">
          <i class="fa-solid fa-xmark"></i>
        </button>
      </div>

      <!-- Suggestion chips -->
      <div class="chat-chips">
        <span class="chat-chip" onclick="chatSuggest('How do I track my complaint?')">📍 Track complaint</span>
        <span class="chat-chip" onclick="chatSuggest('ATM fraud refund process')">🏦 ATM fraud</span>
        <span class="chat-chip" onclick="chatSuggest('How to contest wrong e-challan')">🚦 E-challan</span>
        <span class="chat-chip" onclick="chatSuggest('Train delay refund TDR')">🚂 Train refund</span>
      </div>

      <!-- Message log -->
      <div id="chat-log"></div>

      <!-- Input -->
      <div class="chat-input-area">
        <input id="chat-input" type="text" placeholder="Ask a question or paste your Complaint ID..."
          onkeydown="if(event.key==='Enter' && !event.shiftKey){ event.preventDefault(); chatSend(); }"/>
        <button id="chat-send-btn" onclick="chatSend()" aria-label="Send message">
          <i class="fa-solid fa-paper-plane"></i>
        </button>
      </div>
    </div>
  `;
  document.body.appendChild(widget);
}

// ── Init on DOM ready ─────────────────────────────────────────────────────────
document.addEventListener('DOMContentLoaded', chatInject);
