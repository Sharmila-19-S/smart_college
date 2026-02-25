"use client";

const API_BASE = process.env.NEXT_PUBLIC_API_BASE || "http://localhost:8000/api";
const REQUEST_TIMEOUT_MS = 6000;

function backendHint() {
  if (typeof window !== "undefined") {
    return `Frontend: ${window.location.origin} | Backend: http://localhost:8000`;
  }
  return "Backend: http://localhost:8000";
}

function authHeader() {
  if (typeof window === "undefined") return {};
  const token = localStorage.getItem("sca_token");
  return token ? { Authorization: `Bearer ${token}` } : {};
}

async function parseJson(res) {
  const data = await res.json().catch(() => ({}));
  if (!res.ok) {
    throw new Error(data.detail || data.error || `HTTP ${res.status}`);
  }
  return data;
}

async function fetchWithTimeout(url, options = {}) {
  const controller = new AbortController();
  const timeoutId = setTimeout(() => controller.abort(), REQUEST_TIMEOUT_MS);
  try {
    return await fetch(url, { ...options, signal: controller.signal });
  } finally {
    clearTimeout(timeoutId);
  }
}

export async function apiGet(path) {
  let res;
  try {
    res = await fetchWithTimeout(`${API_BASE}${path}`, { headers: { ...authHeader() }, cache: "no-store" });
  } catch (_) {
    throw new Error(`Backend unreachable/CORS blocked. ${backendHint()}`);
  }
  return parseJson(res);
}

export async function apiPost(path, body) {
  let res;
  try {
    res = await fetchWithTimeout(`${API_BASE}${path}`, {
      method: "POST",
      headers: { "Content-Type": "application/json", ...authHeader() },
      body: JSON.stringify(body),
    });
  } catch (_) {
    throw new Error(`Backend unreachable/CORS blocked. ${backendHint()}`);
  }
  return parseJson(res);
}

export async function apiUpload(file) {
  const formData = new FormData();
  formData.append("file", file);
  let res;
  try {
    res = await fetchWithTimeout(`${API_BASE}/upload`, {
      method: "POST",
      headers: { ...authHeader() },
      body: formData,
    });
  } catch (_) {
    throw new Error(`Backend unreachable/CORS blocked. ${backendHint()}`);
  }
  return parseJson(res);
}

export function apiUrl(path) {
  return `${API_BASE}${path}`;
}

export function wsUrl() {
  const base = process.env.NEXT_PUBLIC_WS_BASE || "ws://localhost:8000/ws/live";
  return base;
}
