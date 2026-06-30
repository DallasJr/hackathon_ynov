/**
 * Configuration API TechCorp Chat.
 * Priorité : paramètre URL ?api= → localStorage → défaut localhost:8080
 */

const STORAGE_KEY_API = "techcorp_api_base_url";
const DEFAULT_API_URL = "http://localhost:8080";

function readQueryApiUrl() {
  const params = new URLSearchParams(window.location.search);
  const api = params.get("api");
  return api ? api.replace(/\/$/, "") : null;
}

function readStoredApiUrl() {
  try {
    return localStorage.getItem(STORAGE_KEY_API);
  } catch {
    return null;
  }
}

export function getApiBaseUrl() {
  return readQueryApiUrl() || readStoredApiUrl() || DEFAULT_API_URL;
}

export function setApiBaseUrl(url) {
  const normalized = url.replace(/\/$/, "");
  try {
    localStorage.setItem(STORAGE_KEY_API, normalized);
  } catch {
    /* quota / private mode */
  }
  return normalized;
}

export const STORAGE_KEYS = {
  conversations: "techcorp_chat_conversations_v1",
  activeId: "techcorp_chat_active_id_v1",
};

export const TYPING = {
  /** Caractères révélés par frame (effet machine à écrire) */
  charsPerTick: 3,
  tickMs: 16,
};

export const HEALTH_POLL_MS = 30_000;
