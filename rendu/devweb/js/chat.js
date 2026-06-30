import { STORAGE_KEYS, TYPING } from "./config.js";

const WELCOME_SUGGESTIONS = [
  "Qu'est-ce qu'un ETF ?",
  "Expliquez la diversification de portefeuille",
  "Qu'est-ce que le rendement composé ?",
  "Comment lire un bilan comptable ?",
];

export function createId() {
  return `conv_${Date.now()}_${Math.random().toString(36).slice(2, 9)}`;
}

export function loadState() {
  try {
    const raw = localStorage.getItem(STORAGE_KEYS.conversations);
    const activeId = localStorage.getItem(STORAGE_KEYS.activeId);
    const conversations = raw ? JSON.parse(raw) : [];
    return { conversations, activeId };
  } catch {
    return { conversations: [], activeId: null };
  }
}

export function saveState(conversations, activeId) {
  try {
    localStorage.setItem(STORAGE_KEYS.conversations, JSON.stringify(conversations));
    if (activeId) {
      localStorage.setItem(STORAGE_KEYS.activeId, activeId);
    }
  } catch {
    /* quota exceeded */
  }
}

export function titleFromMessage(text) {
  const cleaned = text.trim().replace(/\s+/g, " ");
  if (!cleaned) return "Nouvelle conversation";
  return cleaned.length > 42 ? `${cleaned.slice(0, 42)}…` : cleaned;
}

export function createConversation(firstMessage) {
  const now = Date.now();
  return {
    id: createId(),
    title: firstMessage ? titleFromMessage(firstMessage) : "Nouvelle conversation",
    messages: [],
    createdAt: now,
    updatedAt: now,
  };
}

export function renderWelcome(container, onSuggestion) {
  container.innerHTML = `
    <div class="welcome">
      <div class="welcome__icon" aria-hidden="true">
        <svg viewBox="0 0 56 56" fill="none" xmlns="http://www.w3.org/2000/svg">
          <rect width="56" height="56" rx="12" fill="currentColor" opacity="0.12"/>
          <path d="M16 38V18h7.5c4.2 0 7 2.2 7 5.8 0 2.4-1.2 4.3-3.2 5.4 2.6 1 4.2 3.2 4.2 6.2 0 4.3-3.1 7-7.9 7H16zm3.8-16.8h3.4c1.9 0 3.1-1 3.1-2.6s-1.2-2.6-3.1-2.6h-3.4v5.2zm0 13.2h3.9c2.2 0 3.6-1.2 3.6-3.1 0-1.9-1.4-3.1-3.6-3.1h-3.9v6.2zM33 38l5.6-20h4.4l5.6 20h-4l-1.1-3.8h-6.4L37 38h-4zm6.1-7h4.2l-2.1-7.6-2.1 7.6z" fill="currentColor"/>
        </svg>
      </div>
      <h2 class="welcome__title">Assistant Financier TechCorp</h2>
      <p class="welcome__text">
        Bonjour. Je suis l'assistant Phi-3.5-Financial de TechCorp Industries,
        spécialisé en analyse financière, investissements et concepts économiques.
        Comment puis-je vous aider aujourd'hui ?
      </p>
      <div class="welcome__suggestions" role="list">
        ${WELCOME_SUGGESTIONS.map(
          (s) =>
            `<button type="button" class="suggestion-chip" data-suggestion="${escapeAttr(s)}" role="listitem">${escapeHtml(s)}</button>`
        ).join("")}
      </div>
    </div>
  `;

  container.querySelectorAll("[data-suggestion]").forEach((btn) => {
    btn.addEventListener("click", () => onSuggestion(btn.dataset.suggestion));
  });
}

function escapeHtml(str) {
  return str
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;");
}

function escapeAttr(str) {
  return escapeHtml(str).replace(/'/g, "&#39;");
}

export function renderMessage(role, content, { loading = false, error = false } = {}) {
  const el = document.createElement("div");
  el.className = `message message--${role}${loading ? " message--loading" : ""}${error ? " message--error" : ""}`;
  el.dataset.role = role;

  // Valeurs fixes dérivées du rôle — jamais de données utilisateur ici
  const avatarLabel = role === "user" ? "VO" : "TC";
  const roleLabel = role === "user" ? "Vous" : "TechCorp Assistant";

  // Construire la structure commune avec des nœuds DOM (pas d'innerHTML pour le contenu)
  const avatar = document.createElement("div");
  avatar.className = "message__avatar";
  avatar.setAttribute("aria-hidden", "true");
  avatar.textContent = avatarLabel;

  const bubble = document.createElement("div");
  bubble.className = "message__bubble";

  const roleEl = document.createElement("div");
  roleEl.className = "message__role";
  roleEl.textContent = roleLabel;
  bubble.appendChild(roleEl);

  if (loading) {
    // Contenu de chargement : balisage statique sans données utilisateur
    const dots = document.createElement("div");
    dots.className = "typing-dots";
    dots.setAttribute("aria-label", "Réponse en cours");
    dots.innerHTML = "<span></span><span></span><span></span>";
    bubble.appendChild(dots);
  } else {
    // Contenu du message : textContent pour éviter toute injection XSS
    const contentEl = document.createElement("div");
    contentEl.className = "message__content";
    contentEl.textContent = content;
    bubble.appendChild(contentEl);
  }

  el.appendChild(avatar);
  el.appendChild(bubble);
  return el;
}

/**
 * Simule un effet de frappe car le backend ne supporte pas le streaming SSE.
 * Retourne une promesse résolue à la fin de l'animation.
 */
export function typewriterEffect(contentEl, fullText, { onTick } = {}) {
  return new Promise((resolve) => {
    if (window.matchMedia("(prefers-reduced-motion: reduce)").matches) {
      contentEl.textContent = fullText;
      contentEl.classList.remove("message__content--typing");
      resolve();
      return;
    }

    contentEl.classList.add("message__content--typing");
    let index = 0;

    const tick = () => {
      index = Math.min(index + TYPING.charsPerTick, fullText.length);
      contentEl.textContent = fullText.slice(0, index);
      onTick?.();

      if (index < fullText.length) {
        setTimeout(tick, TYPING.tickMs);
      } else {
        contentEl.classList.remove("message__content--typing");
        resolve();
      }
    };

    tick();
  });
}

export function scrollToBottom(container) {
  requestAnimationFrame(() => {
    container.scrollTop = container.scrollHeight;
  });
}
