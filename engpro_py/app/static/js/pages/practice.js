const $ = id => document.getElementById(id);
const FILTERS = ['filter-exam', 'filter-skill', 'filter-level', 'filter-status'];
const cards = [...document.querySelectorAll('#practice-grid > [data-exam]')];

function applyFilters() {
  const [exam, skill, level, status] = FILTERS.map(id => $(id).value);
  const search = $('filter-search').value.trim().toLowerCase();
  let shown = 0;
  for (const card of cards) {
    const d = card.dataset;
    const match = (exam === 'all' || d.exam === exam) && (skill === 'all' || d.skill === skill)
      && (level === 'all' || d.level === level) && (status === 'all' || d.status === status)
      && d.text.toLowerCase().includes(search);
    card.classList.toggle('hidden', !match);
    shown += match;
  }
  $('result-count').textContent = `Hiển thị ${shown} / ${cards.length} bộ đề`;
  $('empty-state').classList.toggle('hidden', shown > 0);
}

FILTERS.forEach(id => $(id).addEventListener('change', applyFilters));
$('filter-search').addEventListener('input', applyFilters);
document.querySelectorAll('[data-reset]').forEach(btn => btn.addEventListener('click', () => {
  FILTERS.forEach(id => { $(id).value = 'all'; });
  $('filter-search').value = '';
  applyFilters();
}));
applyFilters();   // trình duyệt có thể giữ lại lựa chọn cũ khi tải lại trang
