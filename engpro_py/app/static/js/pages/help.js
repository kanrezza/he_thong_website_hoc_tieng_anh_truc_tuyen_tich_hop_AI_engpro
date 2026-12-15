// Lọc câu hỏi theo từ khóa (không phân biệt dấu)
const plain = s => s.normalize('NFD').replace(/[\u0300-\u036f]/g, '').replace(/đ/gi, 'd').toLowerCase();
document.getElementById('faq-search').addEventListener('input', e => {
  const q = plain(e.target.value.trim());
  let shown = 0;
  document.querySelectorAll('.faq-topic').forEach(topic => {
    let visible = 0;
    topic.querySelectorAll('.faq').forEach(item => {
      const match = !q || plain(item.textContent).includes(q);
      item.classList.toggle('hidden', !match);
      if (match) visible++;
      if (q && match) item.open = true;
    });
    topic.classList.toggle('hidden', !visible);
    shown += visible;
  });
  document.getElementById('faq-empty').classList.toggle('hidden', shown > 0);
});
