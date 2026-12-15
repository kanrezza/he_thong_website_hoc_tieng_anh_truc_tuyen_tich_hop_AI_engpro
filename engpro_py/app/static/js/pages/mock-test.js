// Lọc đề theo kỳ thi
document.getElementById('exam-tabs').addEventListener('click', e => {
  const tab = e.target.closest('[data-exam]');
  if (!tab) return;
  document.querySelectorAll('#exam-tabs [data-exam]').forEach(t => t.setAttribute('aria-selected', String(t === tab)));
  document.querySelectorAll('[data-exam-card]').forEach(card =>
    card.classList.toggle('hidden', tab.dataset.exam !== 'all' && card.dataset.examCard !== tab.dataset.exam));
});

// Hỏi lại trước khi bắt đầu một lượt mới
const startModal = document.getElementById('start-modal');
document.getElementById('mock-grid').addEventListener('click', e => {
  const btn = e.target.closest('[data-start]');
  if (!btn) return;
  document.getElementById('start-modal-title').textContent = `Bắt đầu "${btn.dataset.title}"?`;
  document.getElementById('start-modal-questions').textContent = btn.dataset.questions;
  document.getElementById('start-modal-attempts').textContent = btn.dataset.attempts;
  document.getElementById('start-modal-go').href = btn.dataset.start;
  startModal.classList.remove('hidden');
});
document.getElementById('start-modal-cancel').addEventListener('click', () => startModal.classList.add('hidden'));
