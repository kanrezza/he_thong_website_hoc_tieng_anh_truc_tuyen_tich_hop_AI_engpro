// ── Tab ───────────────────────────────────────────────────
document.getElementById('tabs').addEventListener('click', e => {
  const tab = e.target.closest('[data-tab]');
  if (!tab) return;
  document.querySelectorAll('[data-tab]').forEach(t => {
    const on = t === tab;
    t.setAttribute('aria-selected', String(on));
    document.getElementById(t.getAttribute('aria-controls')).classList.toggle('hidden', !on);
  });
});

// ── Lịch hoạt động: ngày có học và ngày có hạn nộp (máy chủ đã đổi sang giờ Việt Nam) ──
const calendar = JSON.parse(document.getElementById('calendar-data').textContent);
const learnedDays = new Set(calendar.days);
const dueDays = new Set(calendar.due);
const [todayY, todayM, todayD] = calendar.today.split('-').map(Number);
const currentMonth = todayY * 12 + todayM - 1;
let shownMonth = currentMonth;

function renderCalendar() {
  const y = Math.floor(shownMonth / 12);
  const m = shownMonth % 12;   // 0 đến 11
  document.getElementById('cal-title').textContent = `Tháng ${m + 1}, ${y}`;

  const firstWeekday = (new Date(Date.UTC(y, m, 1)).getUTCDay() + 6) % 7; // Thứ Hai = 0
  const daysInMonth = new Date(Date.UTC(y, m + 1, 0)).getUTCDate();
  let html = '<span></span>'.repeat(firstWeekday);
  for (let d = 1; d <= daysInMonth; d++) {
    const key = `${y}-${String(m + 1).padStart(2, '0')}-${String(d).padStart(2, '0')}`;
    const isToday = shownMonth === currentMonth && d === todayD;
    const learned = learnedDays.has(key);
    const due = dueDays.has(key);
    html += `
      <span class="h-10 flex flex-col items-center justify-center relative" ${due ? 'title="Có hạn nộp bài kiểm tra"' : ''}>
        ${due ? '<span class="absolute top-0.5 right-1.5 w-1.5 h-1.5 bg-accent rounded-full"></span>' : ''}
        <span class="w-8 h-8 flex items-center justify-center rounded-full
                     ${isToday ? 'border-2 border-primary font-bold text-primary' : ''}
                     ${learned ? 'font-bold text-secondary' : 'text-on-surface-variant'}">${d}</span>
        <span class="w-4 h-0.5 rounded-full ${learned ? 'bg-secondary' : ''}"></span>
      </span>`;
  }
  document.getElementById('cal-days').innerHTML = html;
  document.getElementById('cal-next').disabled = shownMonth >= currentMonth;
  document.getElementById('cal-prev').disabled = shownMonth <= currentMonth - 11;
}
document.getElementById('cal-prev').addEventListener('click', () => { shownMonth--; renderCalendar(); });
document.getElementById('cal-next').addEventListener('click', () => { shownMonth++; renderCalendar(); });
renderCalendar();
