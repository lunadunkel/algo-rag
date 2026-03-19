/**
 * validate.js — валидация формы регистрации (onboarding-3.html)
 *
 * Экспортирует:
 *  - initRegistrationForm(formId)  — основная точка входа
 *  - validators                    — правила валидации, легко расширять
 */

// ─── Правила валидации ────────────────────────────────────────────────────────

export const validators = {
  /** Имя: только буквы (кириллица + латиница), минимум 2 символа */
  name(value) {
    if (!value.trim())            return 'Введи имя';
    if (value.trim().length < 2)  return 'Слишком короткое — минимум 2 символа';
    if (!/^[a-zA-Zа-яА-ЯёЁ\s\-]+$/.test(value.trim()))
                                  return 'Только буквы — кириллица или латиница';
    return null;
  },

  /** Email: стандартный формат */
  email(value) {
    if (!value.trim()) return 'Введи почту';
    if (!/^[^\s@]+@[^\s@]+\.[^\s@]{2,}$/.test(value.trim()))
                       return 'Проверь формат — должно быть name@mail.ru';
    return null;
  },

  /** Username: латиница, цифры, _ и -, от 3 до 20 символов */
  username(value) {
    if (!value.trim())             return 'Введи юзернейм';
    if (value.trim().length < 3)   return 'Минимум 3 символа';
    if (value.trim().length > 20)  return 'Максимум 20 символов';
    if (!/^[a-zA-Z0-9_\-]+$/.test(value.trim()))
                                   return 'Только латиница, цифры, _ и —';
    return null;
  },

  /** Пароль: минимум 8 символов, хотя бы буква и цифра */
  password(value) {
    if (!value)            return 'Введи пароль';
    if (value.length < 8)  return 'Минимум 8 символов';
    if (!/[a-zA-Zа-яА-ЯёЁ]/.test(value)) return 'Добавь хотя бы одну букву';
    if (!/[0-9]/.test(value))             return 'Добавь хотя бы одну цифру';
    return null;
  },
};

// ─── Сила пароля ──────────────────────────────────────────────────────────────

const STRENGTH_LEVELS = [
  { label: 'Очень слабый', color: '#C87878' },
  { label: 'Слабый',       color: '#C87878' },
  { label: 'Средний',      color: '#C8A84A' },
  { label: 'Хороший',      color: '#7FA07F' },
  { label: 'Надёжный',     color: '#5A8A5A' },
];

function calcStrength(value) {
  let score = 0;
  if (value.length >= 8)  score++;
  if (value.length >= 12) score++;
  if (/[A-ZА-ЯЁ]/.test(value))                  score++;
  if (/[0-9]/.test(value))                       score++;
  if (/[^a-zA-Zа-яА-ЯёЁ0-9]/.test(value))       score++;
  return score;
}

function updateStrengthBar(value, wrap, fill, label) {
  if (!value) {
    wrap.classList.remove('visible');
    return;
  }
  wrap.classList.add('visible');

  const score = calcStrength(value);
  const pct   = Math.max(12, score * 20);
  const level = STRENGTH_LEVELS[Math.min(score - 1, 4)] ?? STRENGTH_LEVELS[0];

  fill.style.width      = pct + '%';
  fill.style.background = level.color;
  label.textContent     = level.label;
  label.style.color     = level.color;
}

// ─── Состояния полей ──────────────────────────────────────────────────────────

/**
 * @param {HTMLElement} input
 * @param {'idle'|'valid'|'invalid'} state
 * @param {string} [message]
 */
function setFieldState(input, state, message = '') {
  const group = input.closest('.form-group');
  const msgEl = group?.querySelector('.field-msg');

  input.classList.remove('is-valid', 'is-invalid');
  if (msgEl) {
    msgEl.classList.remove('show-error', 'show-hint');
    msgEl.textContent = '';
  }

  if (state === 'valid') {
    input.classList.add('is-valid');

  } else if (state === 'invalid') {
    input.classList.add('is-invalid');
    if (msgEl) {
      msgEl.textContent = message;
      msgEl.classList.add('show-error');
    }

  } else {
    // idle — восстанавливаем дефолтную подсказку
    if (msgEl?.dataset.hint) {
      msgEl.textContent = msgEl.dataset.hint;
      msgEl.classList.add('show-hint');
    }
  }
}

// ─── Валидация одного поля ────────────────────────────────────────────────────

function validateField(input) {
  const rule      = input.dataset.validate;
  const validator = validators[rule];
  if (!validator) return true;

  const error = validator(input.value);
  if (error) {
    setFieldState(input, 'invalid', error);
    return false;
  }
  setFieldState(input, 'valid');
  return true;
}

// ─── Shake-анимация кнопки ────────────────────────────────────────────────────

function shakeElement(el) {
  el.classList.remove('shake');
  void el.offsetWidth;
  el.classList.add('shake');
  el.addEventListener('animationend', () => el.classList.remove('shake'), { once: true });
}

// ─── Основная функция ─────────────────────────────────────────────────────────

/**
 * Инициализирует валидацию формы регистрации.
 *
 * @param {string} formId — id элемента <form>
 *
 * HTML-соглашения:
 *  - Поля:          <input data-validate="name|email|username|password">
 *  - Сообщение:     <p class="field-msg"> внутри .form-group
 *  - Индикатор пароля:
 *      <div class="strength-wrap">
 *        <div class="strength-track"><div class="strength-fill"></div></div>
 *        <div class="strength-label"></div>
 *      </div>
 *  - Кнопка:        [type="submit"] внутри формы
 *
 * CSS-классы которые нужны в таблице стилей:
 *  - input.is-invalid  — красная рамка + фон
 *  - input.is-valid    — зелёная рамка + фон
 *  - .field-msg.show-error — красный текст
 *  - .field-msg.show-hint  — серый текст
 *  - .strength-wrap.visible — показывает индикатор
 *  - .shake — анимация встряски кнопки
 */
export function initRegistrationForm(formId) {
  const form = document.getElementById(formId);
  if (!form) {
    console.warn(`validate.js: форма #${formId} не найдена`);
    return;
  }

  const inputs    = form.querySelectorAll('[data-validate]');
  const submitBtn = form.querySelector('[type="submit"]');

  // Сохраняем дефолтные подсказки из HTML
  inputs.forEach(input => {
    const msgEl = input.closest('.form-group')?.querySelector('.field-msg');
    if (msgEl?.textContent.trim()) msgEl.dataset.hint = msgEl.textContent.trim();
  });

  // Элементы индикатора силы пароля
  const passwordInput  = form.querySelector('[data-validate="password"]');
  const strengthWrap   = form.querySelector('.strength-wrap');
  const strengthFill   = form.querySelector('.strength-fill');
  const strengthLabel  = form.querySelector('.strength-label');
  const hasStrengthBar = strengthWrap && strengthFill && strengthLabel;

  // ── События ──
  inputs.forEach(input => {

    // Показываем ошибку когда ушли из поля (если что-то ввели)
    input.addEventListener('blur', () => {
      if (input.value) validateField(input);
    });

    // Убираем ошибку сразу как только исправили
    input.addEventListener('input', () => {
      if (input.classList.contains('is-invalid')) validateField(input);

      // Индикатор силы для поля пароля
      if (hasStrengthBar && input === passwordInput) {
        updateStrengthBar(input.value, strengthWrap, strengthFill, strengthLabel);
      }
    });
  });

  // ── Сабмит ──
  form.addEventListener('submit', e => {
    e.preventDefault();

    let isFormValid = true;
    inputs.forEach(input => {
      if (!validateField(input)) isFormValid = false;
    });

    if (!isFormValid) {
      if (submitBtn) shakeElement(submitBtn);
      form.querySelector('input.is-invalid')?.focus();
      return;
    }

    onFormValid(form);
  });
}

// ─── Успешная отправка ────────────────────────────────────────────────────────

async function onFormValid(form) {
  const getValue = rule => form.querySelector(`[data-validate="${rule}"]`)?.value.trim();
  const submitBtn = form.querySelector('[type="submit"]');

  const known_topics   = JSON.parse(sessionStorage.getItem('onb_topics') || '[]');
  const learning_style = sessionStorage.getItem('onb_style') || 'normal';

  const body = {
    name:     getValue('name'),
    email:    getValue('email'),
    username: getValue('username'),
    password: form.querySelector('[data-validate="password"]').value,
    known_topics,
    learning_style,
  };

  if (submitBtn) submitBtn.disabled = true;

  try {
    const res  = await fetch('/api/register', {
      method:  'POST',
      headers: { 'Content-Type': 'application/json' },
      body:    JSON.stringify(body),
    });
    const json = await res.json();

    if (json.ok) {
      localStorage.setItem('algorag_token', json.token);
      sessionStorage.removeItem('onb_topics');
      sessionStorage.removeItem('onb_style');
      window.location.href = 'dashboard.html';
    } else {
      // Показываем ошибку под нужным полем если сервер вернул field
      if (json.field) {
        const input = form.querySelector(`[data-validate="${json.field}"]`);
        if (input) setFieldState(input, 'invalid', json.detail || 'Уже занято');
      } else {
        alert(json.detail || 'Ошибка регистрации');
      }
      if (submitBtn) submitBtn.disabled = false;
    }
  } catch {
    alert('Нет связи с сервером');
    if (submitBtn) submitBtn.disabled = false;
  }
}
