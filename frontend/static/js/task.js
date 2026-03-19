/**
 * task.js — логика страницы задачи
 * Загружает задачи по теме из URL (?topic=algorithms)
 */

import { initChat }        from './chat.js';
import { getTopicFromURL } from './tasks-data.js';
import { getToken, authHeaders } from './auth.js';

let topic           = null;   // текущая тема
let taskIndex       = 0;      // текущий индекс задачи
let selectedCorrect = false;
let answeredCount   = 0;      // сколько задач отвечено в этой сессии

// ── Инициализация ─────────────────────────────────────────────────────────────

export function initTask() {
  topic = getTopicFromURL();
  renderTask(taskIndex);
  initNavButtons();
  initChat({
    messagesId:  'chat-messages',
    inputId:     'chat-input',
    sendBtnId:   'chat-send',
    getContext:  () => currentTaskContext(),
  });
}

// ── Рендер задачи ─────────────────────────────────────────────────────────────

function renderTask(idx) {
  const task = topic.tasks[idx];
  if (!task) return;

  selectedCorrect = false;

  // Мета в шапке
  document.getElementById('topbar-meta').textContent =
    `${topic.breadcrumb} · Задача ${idx + 1} из ${topic.tasks.length}`;

  // Хлебные крошки и счётчик
  document.getElementById('breadcrumb-topic').textContent = topic.title;
  document.getElementById('task-counter').textContent =
    `Задача ${idx + 1} из ${topic.tasks.length}`;

  // Вопрос и подсказка
  document.getElementById('task-question').textContent = task.question;
  document.getElementById('task-hint').textContent     = task.hint || '';

  // Код (если есть)
  const codeBlock = document.getElementById('code-block');
  if (task.code) {
    document.getElementById('code-content').textContent = task.code;
    codeBlock.style.display = '';
  } else {
    codeBlock.style.display = 'none';
  }

  // Варианты ответа
  const list = document.getElementById('options-list');
  list.innerHTML = '';
  task.options.forEach(opt => {
    const el = document.createElement('div');
    el.className = 'option-item';
    el.dataset.correct = opt.correct ? 'true' : 'false';
    el.innerHTML = `<div class="option-radio"></div><span class="option-text">${opt.text}</span>`;
    el.addEventListener('click', () => selectOption(el));
    list.appendChild(el);
  });

  // Сброс состояния
  const expl = document.getElementById('explanation');
  expl.classList.remove('visible', 'is-wrong');
  document.getElementById('expl-head').textContent = '';
  document.getElementById('expl-body').textContent = '';

  const btn = document.getElementById('verify-btn');
  btn.style.display = '';
  btn.classList.remove('ready');
  btn.onclick = () => verifyAnswer(task);

  // Кнопки навигации
  const isLast = idx === topic.tasks.length - 1;
  document.getElementById('prev-btn').disabled = idx === 0;

  const nextBtn = document.getElementById('next-btn');
  nextBtn.disabled = false;
  nextBtn.textContent = isLast ? 'Завершить раздел ✓' : 'Следующая →';
  nextBtn.classList.toggle('finish-btn', isLast);
}

// ── Выбор ответа ──────────────────────────────────────────────────────────────

function selectOption(el) {
  if (document.getElementById('explanation').classList.contains('visible')) return;

  document.querySelectorAll('.option-item').forEach(o => o.classList.remove('selected'));
  el.classList.add('selected');
  selectedCorrect = el.dataset.correct === 'true';

  const btn = document.getElementById('verify-btn');
  if (btn) btn.classList.add('ready');
}

// ── Проверка ──────────────────────────────────────────────────────────────────

function verifyAnswer(task) {
  const selected = document.querySelector('.option-item.selected');
  if (!selected) return;

  document.querySelectorAll('.option-item').forEach(opt => {
    if (opt.classList.contains('selected')) {
      opt.classList.remove('selected');
      opt.classList.add(selectedCorrect ? 'is-correct' : 'is-wrong');
    }
    if (!selectedCorrect && opt.dataset.correct === 'true') {
      opt.classList.add('is-correct');
    }
  });

  const expl = document.getElementById('explanation');
  expl.classList.add('visible');
  document.getElementById('expl-head').textContent = selectedCorrect ? '✓ Правильно!' : '✗ Не совсем...';
  document.getElementById('expl-body').textContent = task.explanation;
  if (!selectedCorrect) expl.classList.add('is-wrong');

  document.getElementById('verify-btn').style.display = 'none';

  if (selectedCorrect) answeredCount++;
}

// ── Навигация ─────────────────────────────────────────────────────────────────

function initNavButtons() {
  document.getElementById('prev-btn').addEventListener('click', () => {
    if (taskIndex > 0) { taskIndex--; renderTask(taskIndex); }
  });

  document.getElementById('next-btn').addEventListener('click', () => {
    const isLast = taskIndex === topic.tasks.length - 1;
    if (isLast) {
      finishSection();
    } else {
      taskIndex++;
      renderTask(taskIndex);
    }
  });
}

// ── Завершение раздела ────────────────────────────────────────────────────────

async function finishSection() {
  // Сохраняем прогресс на сервере
  try {
    await fetch('/api/progress/topic', {
      method:  'POST',
      headers: authHeaders(),
      body:    JSON.stringify({ topic_key: topic.key }),
    });
  } catch (e) {
    console.warn('Не удалось сохранить прогресс:', e);
  }

  // Показываем экран завершения
  showCompletionScreen();
}

function showCompletionScreen() {
  const zone = document.querySelector('.task-zone');
  const total = topic.tasks.length;

  zone.innerHTML = `
    <div class="completion-screen">
      <div class="completion-icon">🎉</div>
      <h2 class="completion-title">Раздел завершён!</h2>
      <p class="completion-subtitle">«${topic.title}»</p>
      <p class="completion-stats">
        Отвечено верно: <strong>${answeredCount} из ${total}</strong>
      </p>
      <div class="completion-actions">
        <a href="roadmap.html" class="btn-primary completion-btn">
          Перейти к следующей теме →
        </a>
        <button class="btn-ghost completion-btn" onclick="location.reload()">
          Пройти ещё раз
        </button>
      </div>
    </div>
  `;
}

// ── Контекст для чата ─────────────────────────────────────────────────────────

function currentTaskContext() {
  const task = topic?.tasks[taskIndex];
  if (!task) return '';
  return `Тема: ${topic.title}. Задача ${taskIndex + 1}: ${task.question}${task.code ? '\nКод: ' + task.code : ''}`;
}
