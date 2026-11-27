// Centralized API Communication Layer
import { CONFIG, getBasePath } from "./config.js";
import { clearSession, getAuthToken } from "./auth.js";

export class ApiError extends Error {
  constructor(message, code = "API_ERROR", status = 500) {
    super(message);
    this.code = code;
    this.status = status;
  }
}

async function request(path, options = {}) {
  const headers = { ...(options.headers || {}) };
  const token = getAuthToken();
  if (token) {
    headers["Authorization"] = `Bearer ${token}`;
  }
  if (options.body && !(options.body instanceof FormData) && !headers["Content-Type"]) {
    headers["Content-Type"] = "application/json";
  }

  let response;
  try {
    response = await fetch(`${CONFIG.API_BASE_URL}${path}`, {
      ...options,
      headers,
    });
  } catch {
    throw new ApiError("Network error. Please check your connection and API configuration.", "NETWORK_ERROR", 0);
  }

  if (response.status === 401) {
    clearSession();
    if (!window.location.pathname.endsWith("login.html")) {
      window.location.href = `${getBasePath()}/login.html?expired=1`;
    }
    throw new ApiError("Your session has expired. Please sign in again.", "UNAUTHORIZED", 401);
  }

  const contentType = response.headers.get("content-type") || "";
  if (contentType.includes("text/csv")) {
    if (!response.ok) throw new ApiError("Failed to export CSV", "EXPORT_ERROR", response.status);
    return response.text();
  }

  const payload = await response.json().catch(() => null);
  if (!response.ok || (payload && payload.success === false)) {
    const err = payload?.error || {};
    throw new ApiError(err.message || `Request failed (${response.status})`, err.code || "API_ERROR", response.status);
  }

  return payload?.data !== undefined ? payload.data : payload;
}

export const api = {
  get: (path) => request(path, { method: "GET" }),
  post: (path, body) => request(path, { method: "POST", body: JSON.stringify(body || {}) }),
  put: (path, body) => request(path, { method: "PUT", body: JSON.stringify(body || {}) }),
  delete: (path) => request(path, { method: "DELETE" }),
  downloadCsv: async (path, filename) => {
    const csvText = await request(path, { method: "GET" });
    const blob = new Blob([csvText], { type: "text/csv;charset=utf-8;" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = filename;
    document.body.appendChild(a);
    a.click();
    a.remove();
    URL.revokeObjectURL(url);
  },
};
