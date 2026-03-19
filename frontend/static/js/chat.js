/**
 * chat.js — AI chat panel
 * Отправляет сообщения на /api/chat с контекстом текущей задачи.
 */

import { getToken } from './auth.js';

/**
 * @param {object} opts
 * @param {string}   opts.messagesId  — id контейнера сообщений
 * @param {string}   opts.inputId     — id textarea
 * @param {string}   opts.sendBtnId   — id кнопки отправки
 * @param {Function} opts.getContext  — функция возвращающая строку контекста текущей задачи
 */
export function initChat({ messagesId, inputId, sendBtnId, getContext = () => '' }) {
  const msgsEl  = document.getElementById(messagesId);
  const inputEl = document.getElementById(inputId);
  const sendEl  = document.getElementById(sendBtnId);

  if (!msgsEl || !inputEl || !sendEl) return;

  // Быстрые кнопки — отправляют вопрос в реальный API
  document.querySelectorAll('.quick-btn').forEach(btn => {
    btn.addEventListener('click', () => {
      const text = btn.textContent.trim();
      sendMessage(msgsEl, text, getContext);
    });
  });

  // Отправка из поля ввода
  sendEl.addEventListener('click', () => {
    const text = inputEl.value.trim();
    if (!text) return;
    inputEl.value = '';
    sendMessage(msgsEl, text, getContext);
  });

  inputEl.addEventListener('keydown', e => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      const text = inputEl.value.trim();
      if (!text) return;
      inputEl.value = '';
      sendMessage(msgsEl, text, getContext);
    }
  });
}

// ── Отправка сообщения ────────────────────────────────────────────────────────

async function sendMessage(msgsEl, text, getContext) {
  appendMessage(msgsEl, text, 'user');

  const typingEl = appendMessage(msgsEl, '...', 'ai typing');

  try {
    const token = getToken();
    const res = await fetch('/api/chat', {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        'Authorization': `Bearer ${token}`,
      },
      body: JSON.stringify({
        message:      text,
        task_context: getContext(),
      }),
    });

    typingEl.remove();

    if (!res.ok) {
      const err = await res.json().catch(() => ({}));
      appendMessage(msgsEl, `Ошибка: ${err.detail || res.status}`, 'ai');
      return;
    }

    const data = await res.json();
    appendMessage(msgsEl, data.answer || 'Нет ответа', 'ai');

  } catch {
    typingEl.remove();
    appendMessage(msgsEl, 'Нет связи с сервером. Проверь что сервер запущен.', 'ai');
  }
}

// ── Вспомогательные ───────────────────────────────────────────────────────────

function appendMessage(container, text, cls) {
  const div = document.createElement('div');
  div.className = `chat-msg ${cls}`;
  // AI-сообщения рендерим как markdown; пользовательские — plain text (безопасно)
  if (cls.includes('ai') && !cls.includes('typing')) {
    div.innerHTML = renderMarkdown(text);
  } else {
    div.textContent = text;
  }
  container.appendChild(div);
  container.scrollTop = container.scrollHeight;
  return div;
}

/** Минимальный markdown → HTML конвертер */
function renderMarkdown(text) {
  const escape = s => s
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;');

  // Нормализуем переносы строк
  text = text.replace(/\r\n/g, '\n').replace(/\r/g, '\n');

  // ── Шаг 1: вырезаем блоки кода до построчной обработки ──────────────────
  // Ловим ```lang\n...код...\n``` в любом варианте (пробел перед языком, без языка и т.д.)
  const codeBlocks = [];
  text = text.replace(/```[ \t]*(\w*)\n?([\s\S]*?)```/g, (_match, lang, code) => {
    const langAttr = lang ? ` class="language-${escape(lang)}"` : '';
    const html = `<pre><code${langAttr}>${escape(code.replace(/\n$/, ''))}</code></pre>`;
    codeBlocks.push(html);
    return `\n\x00CODE${codeBlocks.length - 1}\x00\n`;
  });

  // ── Шаг 2: построчная обработка оставшегося текста ───────────────────────
  const lines = text.split('\n');
  let html = '';
  let inUl = false;
  let inOl = false;

  const closeList = () => {
    if (inUl) { html += '</ul>'; inUl = false; }
    if (inOl) { html += '</ol>'; inOl = false; }
  };

  for (const raw of lines) {
    const line = raw.trimEnd();

    // Плейсхолдер блока кода
    const codeRef = line.match(/^\x00CODE(\d+)\x00$/);
    if (codeRef) {
      closeList();
      html += codeBlocks[parseInt(codeRef[1])];
      continue;
    }

    // Ненумерованный список
    const ulMatch = line.match(/^[ \t]*[-*]\s+(.+)/);
    if (ulMatch) {
      if (!inUl) { closeList(); html += '<ul>'; inUl = true; }
      html += `<li>${inlineMarkdown(escape(ulMatch[1]))}</li>`;
      continue;
    }

    // Нумерованный список
    const olMatch = line.match(/^[ \t]*\d+\.\s+(.+)/);
    if (olMatch) {
      if (!inOl) { closeList(); html += '<ol>'; inOl = true; }
      html += `<li>${inlineMarkdown(escape(olMatch[1]))}</li>`;
      continue;
    }

    closeList();

    // Заголовки
    const h3 = line.match(/^###\s+(.+)/);
    if (h3) { html += `<strong>${inlineMarkdown(escape(h3[1]))}</strong><br>`; continue; }
    const h2 = line.match(/^##\s+(.+)/);
    if (h2) { html += `<strong>${inlineMarkdown(escape(h2[1]))}</strong><br>`; continue; }
    const h1 = line.match(/^#\s+(.+)/);
    if (h1) { html += `<strong>${inlineMarkdown(escape(h1[1]))}</strong><br>`; continue; }

    // Пустая строка
    if (line.trim() === '') { html += '<br>'; continue; }

    // Обычная строка
    html += inlineMarkdown(escape(line)) + '<br>';
  }

  closeList();
  return html.replace(/(<br>\s*){2,}/g, '<br><br>').replace(/(<br>)+$/, '');
}

/** Обрабатывает inline-разметку: **bold**, *italic*, `code` */
function inlineMarkdown(text) {
  return text
    .replace(/\*\*(.+?)\*\*/g, '<strong>$1</strong>')
    .replace(/\*(.+?)\*/g, '<em>$1</em>')
    .replace(/`(.+?)`/g, '<code>$1</code>');
}
