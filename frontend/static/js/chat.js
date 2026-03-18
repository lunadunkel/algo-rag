/**
 * chat.js — AI chat panel
 * Используется на странице задачи (task.html)
 */

const AI_REPLIES = {
  'Объясни проще':
    'Представь полку с пронумерованными ячейками. Первая — номер 0, вторая — 1, третья — 2. arr[2] значит: «возьми из ячейки №2» — а там лежит 3.',
  'Приведи аналогию из жизни':
    'Как вагоны поезда: вагон №0 — первый, №1 — второй, №2 — третий. Python всегда считает с нуля.',
  'Объясни по-другому':
    'Индекс — это смещение от начала массива. arr[0] = 0 шагов от старта = первый элемент. arr[2] = 2 шага = третий = 3.',
  'Причём тут это вообще?':
    'Индексация с нуля — основа всего: циклов, поиска, сортировок. Без этого не разобраться ни с одной структурой данных.',
};

const FALLBACK_REPLY =
  'Понял вопрос! Контекст задачи учтён. Уточни или попробуй быстрые кнопки — они помогут сформулировать.';

/**
 * @param {object} opts
 * @param {string} opts.messagesId  — id контейнера сообщений
 * @param {string} opts.inputId     — id textarea
 * @param {string} opts.sendBtnId   — id кнопки отправки
 * @param {string[]} opts.quickBtnClasses — классы быстрых кнопок
 */
export function initChat({ messagesId, inputId, sendBtnId }) {
  const msgsEl  = document.getElementById(messagesId);
  const inputEl = document.getElementById(inputId);
  const sendEl  = document.getElementById(sendBtnId);

  if (!msgsEl || !inputEl || !sendEl) return;

  // Быстрые кнопки
  document.querySelectorAll('.quick-btn').forEach(btn => {
    btn.addEventListener('click', () => {
      const text = btn.textContent.trim();
      appendMessage(msgsEl, text, 'user');
      const reply = AI_REPLIES[text] ?? FALLBACK_REPLY;
      setTimeout(() => appendMessage(msgsEl, reply, 'ai'), 380);
    });
  });

  // Отправка из поля ввода
  sendEl.addEventListener('click', () => sendUserMessage(msgsEl, inputEl));

  inputEl.addEventListener('keydown', e => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      sendUserMessage(msgsEl, inputEl);
    }
  });
}

function sendUserMessage(msgsEl, inputEl) {
  const text = inputEl.value.trim();
  if (!text) return;
  appendMessage(msgsEl, text, 'user');
  inputEl.value = '';
  setTimeout(() => appendMessage(msgsEl, FALLBACK_REPLY, 'ai'), 420);
}

function appendMessage(container, text, type) {
  const div = document.createElement('div');
  div.className = `chat-msg ${type}`;
  div.textContent = text;
  container.appendChild(div);
  container.scrollTop = container.scrollHeight;
}
