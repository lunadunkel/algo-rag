/**
 * auth.js — общий модуль авторизации
 * Подключается на всех защищённых страницах
 */

const API = '';          // пустая строка = тот же origin (localhost:8000)
const TOKEN_KEY = 'algorag_token';

// ── Токен ────────────────────────────────────────────────────────────────────

export function getToken() {
  return localStorage.getItem(TOKEN_KEY);
}

export function setToken(token) {
  localStorage.setItem(TOKEN_KEY, token);
}

export function clearToken() {
  localStorage.removeItem(TOKEN_KEY);
}

export function authHeaders() {
  return {
    'Content-Type': 'application/json',
    'Authorization': `Bearer ${getToken()}`,
  };
}

// ── API ──────────────────────────────────────────────────────────────────────

export async function loadUser() {
  try {
    const res = await fetch(`${API}/api/me`, { headers: authHeaders() });
    if (!res.ok) return null;
    return await res.json();
  } catch {
    return null;
  }
}

export async function apiLogin(email, password) {
  const res = await fetch(`${API}/api/login`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ email, password }),
  });
  return res.json();
}

export async function apiRegister(data) {
  const res = await fetch(`${API}/api/register`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(data),
  });
  return res.json();
}

// ── Защита страниц ───────────────────────────────────────────────────────────

/** Редиректит на login.html если токена нет. Возвращает false если не авторизован. */
export function guardPage() {
  if (!getToken()) {
    window.location.href = 'login.html';
    return false;
  }
  return true;
}

// ── Sidebar ──────────────────────────────────────────────────────────────────

/** Заполняет сайдбар данными реального пользователя */
export function fillSidebar(user) {
  if (!user) return;

  const name     = user.name     || user.username || '?';
  const username = user.username || '';
  const initials = name.slice(0, 2).toUpperCase();

  const avatarEl   = document.querySelector('.sidebar .avatar');
  const nameEl     = document.querySelector('.sidebar .avatar-info strong');
  const handleEl   = document.querySelector('.sidebar .avatar-info span');
  const greetingEl = document.querySelector('.dash-greeting h2');

  if (avatarEl)   avatarEl.textContent   = initials;
  if (nameEl)     nameEl.textContent     = name;
  if (handleEl)   handleEl.textContent   = `@${username}`;
  if (greetingEl) greetingEl.textContent = `Продолжаем, ${name}`;
}

/** Выход — чистим токен и уходим на логин */
export function logout() {
  clearToken();
  window.location.href = 'login.html';
}
