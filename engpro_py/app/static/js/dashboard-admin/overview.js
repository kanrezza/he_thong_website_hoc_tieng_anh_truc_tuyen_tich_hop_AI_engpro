// Load overview + student progress (merged)
let _adminProgressRows = [];
async function initOverview() {
  try {
    const progressJson = await fetch('/api/admin/students-progress', { credentials: 'include' }).then(r => r.json());
    if (progressJson.success) {
      _adminProgressRows = progressJson.data || [];
      renderAdminProgressTable(_adminProgressRows);
    }
  } catch {}
  loadAdminRevenue();
  loadAnalytics();
}

function fmtVND(n) {
  return Number(n || 0).toLocaleString('vi-VN') + 'đ';
}

// ── Tổng quan: chỉ số tháng này, biểu đồ theo tháng, tiến độ theo khóa ──
// Màu biểu đồ lấy từ bộ màu EngPro, đã kiểm tra phân biệt được với người mù màu
const AN_COLORS = { blue: '#0061a5', orange: '#e07b28', grid: '#eceff2', axis: '#43474e' };
const AN_MIN_MONTHS = 6;
let _anMonths = 6;
const _anCharts = {};
const shortVND = n => n >= 1e9 ? (n / 1e9).toLocaleString('vi-VN', { maximumFractionDigits: 1 }) + ' tỷ'
  : n >= 1e6 ? (n / 1e6).toLocaleString('vi-VN', { maximumFractionDigits: 1 }) + ' tr'
  : n >= 1e3 ? Math.round(n / 1e3) + 'k' : String(n);
const monthLabel = m => { const [y, mo] = m.split('-'); return `T${Number(mo)}/${y.slice(2)}`; };
const monthLong = m => { const [y, mo] = m.split('-'); return `tháng ${Number(mo)}/${y}`; };

document.querySelectorAll('#an-range [data-months]').forEach(btn =>
  btn.addEventListener('click', () => { _anMonths = Number(btn.dataset.months); loadAnalytics(); }));

async function loadAnalytics() {
  document.querySelectorAll('#an-range [data-months]').forEach(btn => {
    const active = Number(btn.dataset.months) === _anMonths;
    btn.setAttribute('aria-pressed', active);
    btn.classList.toggle('bg-primary', active);
    btn.classList.toggle('text-white', active);
    btn.classList.toggle('text-on-surface-variant', !active);
  });
  const errEl = document.getElementById('an-error');
  // Đang tải lại: giữ biểu đồ cũ, làm mờ thay vì xóa trắng
  document.querySelectorAll('#an-revenue-chart, #an-students-chart').forEach(c => c.classList.add('opacity-50'));
  try {
    const json = await fetch('/api/admin/analytics?months=' + _anMonths, { credentials: 'include' }).then(r => r.json());
    if (!json.success) throw new Error(json.message);
    const { months, courses, kpis } = json.data;
    errEl.classList.add('hidden');
    renderAnalyticsKpis(kpis, months[months.length - 1].month);
    renderAnalyticsCharts(months);
    renderCompletion(courses);
  } catch (e) {
    errEl.textContent = 'Không tải được thống kê: ' + (e.message || 'lỗi kết nối');
    errEl.classList.remove('hidden');
  } finally {
    document.querySelectorAll('#an-revenue-chart, #an-students-chart').forEach(c => c.classList.remove('opacity-50'));
  }
}

function renderAnalyticsKpis(k, currentMonth) {
  document.getElementById('an-month-label').textContent = `Số liệu ${monthLong(currentMonth)}, so với tháng trước`;
  // Mức thay đổi: có mũi tên và chữ, không chỉ dựa vào màu
  const delta = (pct, lastValue) => {
    if (pct === null || pct === undefined) {
      return `<span class="text-on-surface-variant">Tháng trước: ${lastValue}</span>`;
    }
    if (pct === 0) return '<span class="text-on-surface-variant">Bằng tháng trước</span>';
    const up = pct > 0;
    return `<span class="inline-flex items-center gap-0.5 font-semibold ${up ? 'text-green-700' : 'text-error'}">
        <span class="material-symbols-outlined text-base" aria-hidden="true">${up ? 'trending_up' : 'trending_down'}</span>${up ? 'Tăng' : 'Giảm'} ${Math.abs(pct)}%</span>
      <span class="text-on-surface-variant">so với tháng trước (${lastValue})</span>`;
  };
  const tile = (label, value, line1, line2) => `
    <div class="bg-white rounded-2xl border border-outline-variant/40 p-5">
      <p class="text-sm text-on-surface-variant">${label}</p>
      <p class="text-3xl font-bold text-primary mt-1">${value}</p>
      <p class="text-xs mt-2 flex flex-wrap items-center gap-x-1">${line1}</p>
      ${line2 ? `<p class="text-xs text-on-surface-variant mt-1">${line2}</p>` : ''}
    </div>`;
  const todo = k.pending_courses + k.pending_enrollments;
  const todoLink = (count, text, section) => `
    <button type="button" onclick="showSection('${section}')" class="w-full flex items-center justify-between gap-2 py-1 text-left hover:text-secondary">
      <span>${text}</span><span class="font-semibold ${count ? 'text-primary' : 'text-on-surface-variant'}">${count}</span>
    </button>`;
  document.getElementById('an-kpis').innerHTML =
    tile('Doanh thu', fmtVND(k.revenue_this_month), delta(k.revenue_change, fmtVND(k.revenue_last_month)),
      `Tổng từ trước tới nay ${fmtVND(k.total_revenue)}`)
    + tile('Học viên mới', k.new_students_this_month, delta(k.new_students_change, k.new_students_last_month),
      `Toàn hệ thống ${k.students} học viên, ${k.teachers} giảng viên, ${k.active_courses} khóa đang mở`)
    + tile('Học viên có học trong 7 ngày', k.active_learners_7d,
      `<span class="text-on-surface-variant">Trên tổng ${k.students} học viên, tính theo thời gian xem bài giảng</span>`)
    + `
    <div class="bg-white rounded-2xl border ${todo ? 'border-amber-300' : 'border-outline-variant/40'} p-5">
      <p class="text-sm text-on-surface-variant flex items-center gap-1.5">
        <span class="material-symbols-outlined text-lg ${todo ? 'text-amber-600' : 'text-green-600'}" aria-hidden="true">${todo ? 'pending_actions' : 'task_alt'}</span>Cần xử lý
      </p>
      <p class="text-3xl font-bold text-primary mt-1">${todo}</p>
      <div class="text-xs text-on-surface mt-1.5 divide-y divide-outline-variant/30">
        ${todoLink(k.pending_courses, 'Khóa học chờ duyệt', 'approve')}
        ${todoLink(k.pending_enrollments, 'Đăng ký chờ kích hoạt', 'enrollments')}
      </div>
    </div>`;
}

function renderAnalyticsCharts(allMonths) {
  // Bỏ các tháng trống ở đầu (trước tháng đầu tiên có số liệu), nhưng luôn giữ ít nhất 6 tháng gần nhất
  const hasData = m => m.revenue > 0 || m.orders > 0 || m.new_students > 0 || m.enrollments > 0;
  const firstData = allMonths.findIndex(hasData);
  const start = firstData < 0 ? Math.max(0, allMonths.length - AN_MIN_MONTHS) : Math.min(firstData, Math.max(0, allMonths.length - AN_MIN_MONTHS));
  const months = allMonths.slice(start);
  document.getElementById('an-range-note').textContent = start > 0
    ? `Hiển thị từ ${monthLong(months[0].month)}, các tháng trước đó chưa có số liệu`
    : `${months.length} tháng gần nhất`;
  renderAnalyticsTable(months);

  if (!window.Chart) {
    ['an-revenue-chart', 'an-students-chart'].forEach(id => {
      document.getElementById(id).parentElement.innerHTML = '<p class="text-sm text-on-surface-variant py-10 text-center">Không tải được thư viện biểu đồ (cần kết nối mạng). Xem số liệu ở bảng bên dưới.</p>';
    });
    return;
  }
  const labels = months.map(m => monthLabel(m.month));
  Chart.defaults.font.family = 'Inter, sans-serif';
  Chart.defaults.color = AN_COLORS.axis;
  // Cột mảnh (tối đa 24px), bo 4px ở đầu cột, một trục; lưới ngang mảnh, không lưới dọc
  const bar = (label, data, color) => ({
    label, data, backgroundColor: color, hoverBackgroundColor: color,
    maxBarThickness: 24, borderRadius: { topLeft: 4, topRight: 4 }, borderSkipped: 'start',
    borderColor: '#ffffff', borderWidth: { left: 1, right: 1 },
  });
  const tooltip = {
    backgroundColor: '#ffffff', titleColor: '#181c1e', bodyColor: '#43474e', borderColor: '#c4c6cf', borderWidth: 1,
    padding: 10, boxPadding: 4, usePointStyle: true,
    titleFont: { weight: '600' }, bodyFont: { size: 12 },
  };
  const scales = yTicks => ({
    x: { grid: { display: false }, border: { color: AN_COLORS.grid }, ticks: { font: { size: 11 } } },
    y: { beginAtZero: true, grace: '10%', grid: { color: AN_COLORS.grid }, border: { display: false }, ticks: { font: { size: 11 }, ...yTicks } },
  });

  _anCharts.revenue?.destroy();
  _anCharts.revenue = new Chart(document.getElementById('an-revenue-chart'), {
    type: 'bar',
    data: { labels, datasets: [bar('Doanh thu', months.map(m => m.revenue), AN_COLORS.blue)] },
    options: {
      responsive: true, maintainAspectRatio: false,
      interaction: { mode: 'index', intersect: false },
      plugins: {
        legend: { display: false },
        tooltip: { ...tooltip, callbacks: {
          title: items => 'T' + monthLong(months[items[0].dataIndex].month).slice(1),
          label: ctx => ` ${fmtVND(ctx.parsed.y)}`,
          afterLabel: ctx => ` ${months[ctx.dataIndex].orders} lượt đăng ký có phí`,
        } },
      },
      scales: scales({ callback: v => shortVND(v), maxTicksLimit: 6 }),
    },
  });

  _anCharts.students?.destroy();
  _anCharts.students = new Chart(document.getElementById('an-students-chart'), {
    type: 'bar',
    data: {
      labels,
      datasets: [
        bar('Học viên mới', months.map(m => m.new_students), AN_COLORS.blue),
        bar('Lượt vào học', months.map(m => m.enrollments), AN_COLORS.orange),
      ],
    },
    options: {
      responsive: true, maintainAspectRatio: false,
      interaction: { mode: 'index', intersect: false },
      datasets: { bar: { categoryPercentage: 0.7, barPercentage: 0.9 } },
      plugins: {
        legend: { display: false },
        tooltip: { ...tooltip, callbacks: {
          title: items => 'T' + monthLong(months[items[0].dataIndex].month).slice(1),
          label: ctx => ` ${ctx.dataset.label}: ${ctx.parsed.y}`,
        } },
      },
      scales: scales({ precision: 0, maxTicksLimit: 6 }),
    },
  });
}

// Bảng số liệu tương ứng với hai biểu đồ (đọc được không cần rê chuột)
function renderAnalyticsTable(months) {
  document.getElementById('an-table').innerHTML = [...months].reverse().map(m => `
    <tr>
      <td class="px-5 py-2 text-on-surface whitespace-nowrap">${'T' + monthLong(m.month).slice(1)}</td>
      <td class="px-4 py-2 text-right text-on-surface">${fmtVND(m.revenue)}</td>
      <td class="px-4 py-2 text-right text-on-surface-variant">${m.orders}</td>
      <td class="px-4 py-2 text-right text-on-surface-variant">${m.new_students}</td>
      <td class="px-4 py-2 text-right text-on-surface-variant">${m.enrollments}</td>
    </tr>`).join('');
}

function renderCompletion(courses) {
  const box = document.getElementById('an-completion');
  if (!courses.length) {
    box.innerHTML = '<tr><td colspan="5" class="px-5 py-8 text-center text-sm text-on-surface-variant">Chưa có khóa học nào đang mở.</td></tr>';
    return;
  }
  box.innerHTML = courses.slice(0, 20).map(c => `
    <tr>
      <td class="px-5 py-3">
        <p class="font-semibold text-on-surface">${esc(c.title)}</p>
        <p class="text-xs text-on-surface-variant">${esc(c.teacher_name)}</p>
      </td>
      <td class="px-4 py-3 text-right tabular-nums">${c.students}</td>
      <td class="px-4 py-3">
        ${c.students
          ? `<div class="flex items-center gap-2">
               <div class="flex-1 h-2 rounded-full bg-blue-100 overflow-hidden" role="meter" aria-valuemin="0" aria-valuemax="100" aria-valuenow="${c.avg_progress}" aria-label="Tiến độ trung bình">
                 <div class="h-full rounded-full" style="width:${c.avg_progress}%;background:${AN_COLORS.blue}"></div>
               </div>
               <span class="w-10 text-right text-xs tabular-nums text-on-surface">${c.avg_progress}%</span>
             </div>`
          : '<span class="text-xs text-on-surface-variant">Chưa có học viên</span>'}
      </td>
      <td class="px-4 py-3 text-right tabular-nums">
        ${c.students ? `${c.completed}/${c.students} <span class="text-xs text-on-surface-variant">(${c.completion_rate}%)</span>` : '—'}
      </td>
      <td class="px-4 py-3 text-xs">
        ${c.finished_unconfirmed
          ? `<span class="inline-flex items-center gap-1 text-amber-800"><span class="material-symbols-outlined text-base text-amber-600" aria-hidden="true">schedule</span>${c.finished_unconfirmed} học viên đã học xong, chờ giảng viên xác nhận</span>`
          : '<span class="text-on-surface-variant">—</span>'}
      </td>
    </tr>`).join('');
}

async function loadAdminRevenue() {
  try {
    const res  = await fetch('/api/admin/revenue', { credentials: 'include' });
    const json = await res.json();
    if (!json.success) return;
    const d = json.data;
    document.getElementById('rev-total-note').textContent = `Tổng doanh thu ${fmtVND(d.total)}, sắp theo doanh thu cao nhất`;

    const tbody = document.getElementById('rev-tbody');
    if (!d.by_course || !d.by_course.length) {
      tbody.innerHTML = '<tr><td colspan="4" class="px-4 py-10 text-center text-sm text-on-surface-variant">Chưa có doanh thu nào.</td></tr>';
      return;
    }
    tbody.innerHTML = d.by_course.map(c => `
      <tr class="hover:bg-surface-low/40 transition-colors">
        <td class="px-5 py-3 font-medium text-on-surface">${esc(c.title)}</td>
        <td class="px-4 py-3 text-right text-on-surface-variant">${fmtVND(c.price)}</td>
        <td class="px-4 py-3 text-right text-on-surface-variant">${c.enrollments}</td>
        <td class="px-5 py-3 text-right font-semibold text-on-surface">${fmtVND(c.revenue)}</td>
      </tr>`).join('');
  } catch(e) { console.error(e); }
}

async function exportRevenueExcel() {
  const btn = event.currentTarget;
  btn.disabled = true;
  btn.innerHTML = '<span class="material-symbols-outlined text-sm animate-spin">sync</span> Đang xuất...';
  try {
    const res  = await fetch('/api/admin/revenue', { credentials: 'include' });
    const json = await res.json();
    if (!json.success) return;
    const d = json.data;
    const wb = XLSX.utils.book_new();

    // ── Sheet 1: Chi tiết doanh thu từng tháng theo khóa ───
    // Gom data theo tháng
    const monthMap = {};
    (d.by_month_course || []).forEach(r => {
      if (!monthMap[r.month]) monthMap[r.month] = [];
      monthMap[r.month].push(r);
    });

    const rows = [
      ['BÁO CÁO DOANH THU CHI TIẾT – ENGPRO'],
      ['Xuất lúc: ' + new Date().toLocaleString('vi-VN')],
      [],
      ['Tháng', 'Khóa học', 'Học phí/người (đ)', 'Số học viên', 'Doanh thu (đ)'],
    ];

    const months = Object.keys(monthMap).sort();
    months.forEach(month => {
      const items = monthMap[month];
      let monthTotal = 0;
      items.forEach(r => {
        rows.push([month, r.course_title, Number(r.price), Number(r.enrollments), Number(r.revenue)]);
        monthTotal += Number(r.revenue);
      });
      // Dòng tổng tháng
      rows.push(['', 'Tổng tháng ' + month, '', '', monthTotal]);
      rows.push([]); // khoảng trắng
    });

    // Tổng tất cả
    rows.push(['', 'TỔNG DOANH THU', '', '', Number(d.total || 0)]);

    const ws1 = XLSX.utils.aoa_to_sheet(rows);
    ws1['!cols'] = [{ wch: 10 }, { wch: 28 }, { wch: 20 }, { wch: 14 }, { wch: 18 }];
    XLSX.utils.book_append_sheet(wb, ws1, 'Chi tiết theo tháng');

    // ── Sheet 2: Tổng hợp theo tháng ───────────────────────
    const monthSummary = [
      ['Tháng', 'Số đăng ký', 'Doanh thu (đ)'],
      ...(d.monthly || []).map(m => [m.month, Number(m.cnt), Number(m.revenue)]),
      [],
      ['Tổng', '', Number(d.total || 0)],
    ];
    const ws2 = XLSX.utils.aoa_to_sheet(monthSummary);
    ws2['!cols'] = [{ wch: 12 }, { wch: 14 }, { wch: 18 }];
    XLSX.utils.book_append_sheet(wb, ws2, 'Tổng hợp theo tháng');

    const date = new Date().toISOString().slice(0, 10);
    XLSX.writeFile(wb, `EngPro_Doanhthu_${date}.xlsx`);
  } catch(e) { console.error(e); alert('Xuất file thất bại!'); }
  finally {
    btn.disabled = false;
    btn.innerHTML = '<span class="material-symbols-outlined text-sm">download</span> Xuất file doanh thu';
  }
}

// ── Admin Statistics ──────────────────────────────────────

function renderAdminProgressTable(list) {
  const tbody   = document.getElementById('admin-progress-tbody');
  const countEl = document.getElementById('admin-progress-count');
  countEl.textContent = list.length + ' học viên';
  if (!list.length) {
    tbody.innerHTML = '<tr><td colspan="5" class="px-5 py-12 text-center text-sm text-on-surface-variant">Chưa có học viên nào.</td></tr>';
    return;
  }
  tbody.innerHTML = list.map(u => {
    const pct = u.avg_progress != null ? Math.round(u.avg_progress) : null;
    const progressBar = pct != null
      ? `<div class="flex items-center gap-2">
           <div class="w-24 bg-surface-low rounded-full h-1.5">
             <div class="bg-secondary h-1.5 rounded-full" style="width:${pct}%"></div>
           </div>
           <span class="text-xs text-on-surface-variant">${pct}%</span>
         </div>`
      : '<span class="text-xs text-on-surface-variant">—</span>';
    const statusBadge = u.status === 'active'
      ? '<span class="px-1.5 py-0.5 bg-green-100 text-green-700 rounded text-xs font-semibold">Hoạt động</span>'
      : '<span class="px-1.5 py-0.5 bg-red-100 text-error rounded text-xs font-semibold">Đã khóa</span>';
    const lastEnrolled = u.last_enrolled
      ? new Date(u.last_enrolled).toLocaleDateString('vi-VN')
      : '—';
    return `
      <tr class="hover:bg-surface-low/50 transition-colors progress-row"
          data-name="${esc((u.name || '').toLowerCase())}" data-email="${esc((u.email || '').toLowerCase())}">
        <td class="px-5 py-3.5">
          <p class="font-semibold text-on-surface text-sm">${esc(u.name)}</p>
          <p class="text-xs text-on-surface-variant">${esc(u.email)}</p>
        </td>
        <td class="px-4 py-3.5">${statusBadge}</td>
        <td class="px-4 py-3.5 text-sm text-on-surface">${u.courses_enrolled || 0} khóa</td>
        <td class="px-4 py-3.5">${progressBar}</td>
        <td class="px-4 py-3.5 text-xs text-on-surface-variant">${lastEnrolled}</td>
      </tr>`;
  }).join('');
}

function filterAdminProgress(q) {
  const term = q.toLowerCase().trim();
  const filtered = term
    ? _adminProgressRows.filter(u =>
        (u.name || '').toLowerCase().includes(term) ||
        (u.email || '').toLowerCase().includes(term)
      )
    : _adminProgressRows;
  renderAdminProgressTable(filtered);
}
