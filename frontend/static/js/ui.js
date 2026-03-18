/**
 * ui.js — shared UI utilities
 * Подключается на всех страницах
 */

/**
 * Переключение level-карточек (онбординг / профиль)
 * @param {HTMLElement} clickedCard
 */
export function initLevelCards(container) {
  if (!container) return;
  container.querySelectorAll('.level-card').forEach(card => {
    card.addEventListener('click', () => {
      container.querySelectorAll('.level-card').forEach(c => c.classList.remove('selected'));
      card.classList.add('selected');
    });
  });
}

/**
 * Чекбокс-карточки (онбординг шаг 1)
 * @param {HTMLElement} container
 */
export function initCheckCards(container) {
  if (!container) return;
  container.querySelectorAll('.check-card').forEach(card => {
    card.addEventListener('click', () => {
      const isChecked = card.classList.toggle('is-checked');
      const box = card.querySelector('.check-box');
      if (box) box.textContent = isChecked ? '✓' : '';
    });
  });
}
