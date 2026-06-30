import { getApiBaseUrl, HEALTH_POLL_MS } from "./config.js";
import {
  ApiError,
  fetchHealth,
  fetchStatus,
  sendChatMessage,
  supportsStreaming,
} from "./api.js";
import {
  createConversation,
  loadState,
  renderMessage,
  renderWelcome,
  saveState,
  scrollToBottom,
  titleFromMessage,
  typewriterEffect,
} from "./chat.js";

const els = {
  messages: document.getElementById("messages"),
  form: document.getElementById("composer-form"),
  input: document.getElementById("message-input"),
  sendBtn: document.getElementById("btn-send"),
  errorBanner: document.getElementById("error-banner"),
  statusBadge: document.getElementById("status-badge"),
  statusDot: document.getElementById("status-dot"),
  statusText: document.getElementById("status-text"),
  modelInfo: document.getElementById("model-info"),
  historyList: document.getElementById("history-list"),
  btnNewChat: document.getElementById("btn-new-chat"),
  btnClearChat: document.getElementById("btn-clear-chat"),
  sidebar: document.getElementById("sidebar"),
  sidebarToggle: document.getElementById("sidebar-toggle"),
  sidebarOverlay: document.getElementById("sidebar-overlay"),
};

let state = loadState();
let isLoading = false;
let healthTimer = null;

function getActiveConversation() {
  return state.conversations.find((c) => c.id === state.activeId) || null;
}

function ensureActiveConversation() {
  if (!state.activeId || !getActiveConversation()) {
    const conv = createConversation();
    state.conversations.unshift(conv);
    state.activeId = conv.id;
    saveState(state.conversations, state.activeId);
  }
  return getActiveConversation();
}

function showError(message) {
  els.errorBanner.textContent = message;
  els.errorBanner.classList.remove("hidden");
}

function hideError() {
  els.errorBanner.classList.add("hidden");
  els.errorBanner.textContent = "";
}

function setLoading(loading) {
  isLoading = loading;
  els.sendBtn.disabled = loading;
  els.input.disabled = loading;
}

function renderHistoryList() {
  const sorted = [...state.conversations].sort((a, b) => b.updatedAt - a.updatedAt);
  els.historyList.innerHTML = sorted
    .map(
      (conv) => `
      <li class="history-item${conv.id === state.activeId ? " history-item--active" : ""}">
        <button type="button" class="history-item__btn" data-id="${conv.id}">
          <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true">
            <path d="M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z"/>
          </svg>
          <span>${escapeHtml(conv.title)}</span>
        </button>
      </li>`
    )
    .join("");

  els.historyList.querySelectorAll("[data-id]").forEach((btn) => {
    btn.addEventListener("click", () => switchConversation(btn.dataset.id));
  });
}

function escapeHtml(str) {
  return str
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;");
}

function renderMessages() {
  const conv = getActiveConversation();
  els.messages.innerHTML = "";

  if (!conv || conv.messages.length === 0) {
    renderWelcome(els.messages, (text) => {
      els.input.value = text;
      els.input.focus();
      handleSubmit();
    });
    return;
  }

  conv.messages.forEach((msg) => {
    const el = renderMessage(msg.role, msg.content, { error: msg.error });
    els.messages.appendChild(el);
  });
  scrollToBottom(els.messages);
}

function switchConversation(id) {
  state.activeId = id;
  saveState(state.conversations, state.activeId);
  renderHistoryList();
  renderMessages();
  closeSidebar();
}

function startNewConversation() {
  const conv = createConversation();
  state.conversations.unshift(conv);
  state.activeId = conv.id;
  saveState(state.conversations, state.activeId);
  renderHistoryList();
  renderMessages();
  els.input.focus();
  closeSidebar();
}

function clearCurrentConversation() {
  const conv = getActiveConversation();
  if (!conv) return;
  conv.messages = [];
  conv.updatedAt = Date.now();
  saveState(state.conversations, state.activeId);
  renderMessages();
}

async function handleSubmit(event) {
  event?.preventDefault();
  const text = els.input.value.trim();
  if (!text || isLoading) return;

  hideError();
  const conv = ensureActiveConversation();

  if (conv.messages.length === 0) {
    conv.title = titleFromMessage(text);
  }

  conv.messages.push({ role: "user", content: text, timestamp: Date.now() });
  conv.updatedAt = Date.now();
  saveState(state.conversations, state.activeId);

  els.input.value = "";
  autoResizeInput();
  renderHistoryList();
  renderMessages();

  scrollToBottom(els.messages);

  const loadingEl = renderMessage("assistant", "", { loading: true });
  els.messages.appendChild(loadingEl);
  scrollToBottom(els.messages);
  setLoading(true);

  try {
    const data = await sendChatMessage(text);
    loadingEl.remove();

    const assistantMsg = {
      role: "assistant",
      content: data.response,
      model: data.model,
      timestamp: Date.now(),
    };
    conv.messages.push(assistantMsg);
    conv.updatedAt = Date.now();
    saveState(state.conversations, state.activeId);

    const msgEl = renderMessage("assistant", "");
    els.messages.appendChild(msgEl);
    const contentEl = msgEl.querySelector(".message__content");

    if (supportsStreaming()) {
      contentEl.textContent = data.response;
    } else {
      await typewriterEffect(contentEl, data.response, {
        onTick: () => scrollToBottom(els.messages),
      });
    }
    scrollToBottom(els.messages);
  } catch (err) {
    loadingEl.remove();
    const detail =
      err instanceof ApiError
        ? err.message
        : "Une erreur inattendue s'est produite.";
    showError(detail);

    const errEl = renderMessage("assistant", detail, { error: true });
    els.messages.appendChild(errEl);
    conv.messages.push({
      role: "assistant",
      content: detail,
      error: true,
      timestamp: Date.now(),
    });
    saveState(state.conversations, state.activeId);
    scrollToBottom(els.messages);
  } finally {
    setLoading(false);
    els.input.focus();
  }
}

function setConnectionStatus(mode, text) {
  els.statusBadge.className = `status-badge status-badge--${mode}`;
  els.statusText.textContent = text;
}

/** Backend actif : /status est la source de vérité, /health en secours. */
function resolveActiveBackend(status, health) {
  return (
    status?.active_backend ||
    status?.inference_backend ||
    health?.active_backend ||
    "none"
  );
}

function connectionLabelForBackend(backend, status, health) {
  switch (backend) {
    case "triton":
      return health?.triton_ready
        ? { mode: "ok", text: "Connecté (Triton)" }
        : { mode: "degraded", text: "Triton indisponible" };
    case "ollama":
      return { mode: "ok", text: "IA connectée (Ollama)" };
    case "local":
      return { mode: "ok", text: "IA connectée (local)" };
    case "demo":
      return { mode: "degraded", text: "Mode démo" };
    default:
      if (status?.inference_status === "ready" && status?.ollama_url) {
        return { mode: "ok", text: "Ollama connecté" };
      }
      if (status?.inference_status === "ready") {
        return { mode: "ok", text: "Connecté" };
      }
      return { mode: "error", text: "IA indisponible" };
  }
}

function applyConnectionBadge(status, health) {
  const backend = resolveActiveBackend(status, health);
  const { mode, text } = connectionLabelForBackend(backend, status, health);
  setConnectionStatus(mode, text);
  return backend;
}

async function checkHealth() {
  setConnectionStatus("loading", "Vérification…");
  const apiUrl = getApiBaseUrl();

  let status;
  try {
    status = await fetchStatus();
  } catch {
    setConnectionStatus("error", "Déconnecté");
    els.modelInfo.textContent = `API : ${apiUrl}`;
    return;
  }

  let backend = applyConnectionBadge(status, null);
  els.modelInfo.textContent = `${status.default_model} · API ${status.version}`;

  try {
    const health = await fetchHealth();
    if (health.api === "ok") {
      backend = applyConnectionBadge(status, health);
    } else {
      setConnectionStatus("error", "Déconnecté");
    }
    console.info(
      `[TechCorp] API ${apiUrl} · backend=${backend} · streaming=${supportsStreaming()}`
    );
  } catch {
    console.info(
      `[TechCorp] API ${apiUrl} · backend=${backend} (status only) · streaming=${supportsStreaming()}`
    );
  }
}

function autoResizeInput() {
  els.input.style.height = "auto";
  els.input.style.height = `${Math.min(els.input.scrollHeight, 160)}px`;
}

function closeSidebar() {
  els.sidebar.classList.remove("sidebar--open");
  els.sidebarOverlay.hidden = true;
  els.sidebarToggle.setAttribute("aria-expanded", "false");
}

function openSidebar() {
  els.sidebar.classList.add("sidebar--open");
  els.sidebarOverlay.hidden = false;
  els.sidebarToggle.setAttribute("aria-expanded", "true");
}

function initSidebar() {
  els.sidebarToggle.addEventListener("click", () => {
    if (els.sidebar.classList.contains("sidebar--open")) {
      closeSidebar();
    } else {
      openSidebar();
    }
  });
  els.sidebarOverlay.addEventListener("click", closeSidebar);
}

function init() {
  if (state.conversations.length === 0) {
    const conv = createConversation();
    state.conversations.push(conv);
    state.activeId = conv.id;
    saveState(state.conversations, state.activeId);
  }

  renderHistoryList();
  renderMessages();
  checkHealth();
  healthTimer = setInterval(checkHealth, HEALTH_POLL_MS);

  els.form.addEventListener("submit", handleSubmit);
  els.btnNewChat.addEventListener("click", startNewConversation);
  els.btnClearChat.addEventListener("click", clearCurrentConversation);

  els.input.addEventListener("input", autoResizeInput);
  els.input.addEventListener("keydown", (e) => {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      handleSubmit();
    }
  });

  initSidebar();
  autoResizeInput();
}

init();
