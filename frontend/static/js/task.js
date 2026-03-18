/**
 * task.js — логика страницы задачи
 * Управляет выбором ответа, проверкой и объяснением
 */

import { initChat } from './chat.js';

let selectedCorrect = false;

export function initTask() {
  initOptions();
  initVerifyButton();
  initNavButtons();
  initChat({
    messagesId: 'chat-messages',
    inputId:    'chat-input',
    sendBtnId:  'chat-send',
  });
}

function initOptions() {
  document.querySelectorAll('.option-item').forEach(opt => {
    opt.addEventListener('click', () => {
      // Если уже проверили — блокируем повторный выбор
      if (document.getElementById('explanation')?.classList.contains('visible')) return;

      document.querySelectorAll('.option-item').forEach(o => o.classList.remove('selected'));
      opt.classList.add('selected');

      // data-correct="true" на правильном варианте
      selectedCorrect = opt.dataset.correct === 'true';

      const btn = document.getElementById('verify-btn');
      if (btn) btn.classList.add('ready');
    });
  });
}

function initVerifyButton() {
  const btn  = document.getElementById('verify-btn');
  const expl = document.getElementById('explanation');
  if (!btn || !expl) return;

  btn.addEventListener('click', () => {
    document.querySelectorAll('.option-item').forEach(opt => {
      if (opt.classList.contains('selected')) {
        opt.classList.remove('selected');
        opt.classList.add(selectedCorrect ? 'is-correct' : 'is-wrong');
      }
    });

    expl.classList.add('visible');
    if (!selectedCorrect) {
      expl.classList.add('is-wrong');
      expl.querySelector('.explanation-head').textContent = '✗ Не совсем...';
      expl.querySelector('.explanation-body').textContent =
        'Правильный ответ — 3. В Python индексы начинаются с 0: arr[0]=1, arr[1]=2, arr[2]=3.';
    }

    btn.style.display = 'none';
  });
}

function initNavButtons() {
  // «Предыдущая» / «Следующая» — сбросить состояние для демо
  document.querySelectorAll('.task-nav-btn').forEach(btn => {
    btn.addEventListener('click', resetTask);
  });
}

function resetTask() {
  document.querySelectorAll('.option-item').forEach(o =>
    o.classList.remove('selected', 'is-correct', 'is-wrong')
  );

  const expl = document.getElementById('explanation');
  if (expl) {
    expl.classList.remove('visible', 'is-wrong');
    expl.querySelector('.explanation-head').textContent = '✓ Правильно!';
    expl.querySelector('.explanation-body').textContent =
      'В Python индексация начинается с 0. Значит arr[0] = 1, arr[1] = 2, arr[2] = 3. Ты обратился к третьему элементу по индексу 2 — это 3.';
  }

  const btn = document.getElementById('verify-btn');
  if (btn) {
    btn.style.display = '';
    btn.classList.remove('ready');
  }

  selectedCorrect = false;
}
