EngProInsights.mount(document.getElementById('ai-insights'));

// Lọc lịch sử làm bài theo loại đề
document.getElementById('filters').addEventListener('click', e => {
  const btn = e.target.closest('[data-filter]');
  if (!btn) return;
  document.querySelectorAll('#filters [data-filter]').forEach(b => b.setAttribute('aria-pressed', String(b === btn)));
  const type = btn.dataset.filter;
  const list = document.getElementById('history-rows');
  if (!list) return;   // chưa làm bài nào
  // Gỡ hẳn dòng không khớp khỏi danh sách thay vì ẩn, để đường kẻ giữa các dòng (divide-y) vẫn đúng
  const rows = historyRows.filter(row => type === 'all' || row.dataset.type === type);
  list.replaceChildren(...rows);
  document.getElementById('history-none').classList.toggle('hidden', rows.length > 0);
});
const historyRows = [...document.querySelectorAll('#history-rows > div')];
