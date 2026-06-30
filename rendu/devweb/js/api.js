import { getApiBaseUrl } from "./config.js";

export class ApiError extends Error {
  constructor(message, { status = 0, detail = null } = {}) {
    super(message);
    this.name = "ApiError";
    this.status = status;
    this.detail = detail;
  }
}

async function request(path, options = {}) {
  const base = getApiBaseUrl();
  const url = `${base}${path}`;
  let response;

  try {
    response = await fetch(url, {
      ...options,
      headers: {
        "Content-Type": "application/json",
        ...options.headers,
      },
    });
  } catch {
    throw new ApiError(
      `Impossible de joindre l'API (${base}). Vérifiez que le service est démarré.`,
      { status: 0 }
    );
  }

  let body = null;
  const contentType = response.headers.get("content-type") || "";
  if (contentType.includes("application/json")) {
    body = await response.json();
  } else {
    body = await response.text();
  }

  if (!response.ok) {
    const detail =
      typeof body === "object" && body?.detail
        ? body.detail
        : typeof body === "string"
          ? body
          : null;
    throw new ApiError(
      detail || `Erreur HTTP ${response.status}`,
      { status: response.status, detail }
    );
  }

  return body;
}

/** POST /chat — pas de streaming SSE côté backend */
export async function sendChatMessage(message, model) {
  const payload = { message };
  if (model) payload.model = model;
  return request("/chat", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export async function fetchHealth() {
  return request("/health", { method: "POST" });
}

export async function fetchStatus() {
  return request("/status", { method: "GET" });
}

export async function fetchModels() {
  return request("/models", { method: "GET" });
}

export function supportsStreaming() {
  return false;
}
