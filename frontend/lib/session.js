"use client";

export function getTheme() {
  if (typeof window === "undefined") return "dark";
  return localStorage.getItem("sca_theme") || "dark";
}

export function setTheme(theme) {
  if (typeof window === "undefined") return;
  localStorage.setItem("sca_theme", theme);
  document.documentElement.classList.toggle("light", theme === "light");
}

export function getToken() {
  if (typeof window === "undefined") return "";
  return localStorage.getItem("sca_token") || "";
}

export function setToken(token) {
  if (typeof window === "undefined") return;
  localStorage.setItem("sca_token", token);
}

export function clearToken() {
  if (typeof window === "undefined") return;
  localStorage.removeItem("sca_token");
}
