// ── Tiến độ học tập theo khóa (số liệu tổng quan do máy chủ dựng) ──

async function loadCourseProgress(courseId) {
  const tableEl = document.getElementById('stats-progress-table');
  const countEl = document.getElementById('stats-student-count');
  if (!courseId) {
    tableEl.innerHTML = '<div class="px-5 py-12 text-center text-sm text-on-surface-variant">Chọn một khóa học để xem tiến độ học sinh.</div>';
    countEl.textContent = '';
    return;
  }
  tableEl.innerHTML = '<div class="px-5 py-10 text-center text-sm text-on-surface-variant">Đang tải...</div>';
  countEl.textContent = '';
  try {
    const res  = await fetch('/api/gv/courses/' + courseId + '/student-progress', { credentials: 'include' });
    const json = await res.json();
    if (!json.success) { tableEl.innerHTML = '<div class="px-5 py-10 text-center text-sm text-error">Lỗi tải dữ liệu</div>'; return; }
    const { total_lectures, tests, students } = json.data;
    countEl.textContent = students.length + ' học sinh';

    if (!students.length) {
      tableEl.innerHTML = '<div class="px-5 py-12 text-center text-sm text-on-surface-variant">Chưa có học sinh nào đăng ký khóa học này.</div>';
      return;
    }

    const statusBadge = s => ({
      active:    '<span class="px-1.5 py-0.5 bg-green-100 text-green-700 rounded text-xs font-semibold">Đang học</span>',
      completed: '<span class="px-1.5 py-0.5 bg-blue-100 text-blue-700 rounded text-xs font-semibold">Hoàn thành</span>',
    }[s] || '<span class="px-1.5 py-0.5 bg-gray-100 text-gray-600 rounded text-xs font-semibold">' + esc(s) + '</span>');

    const rows = students.map((s, si) => {
      const progressPct = total_lectures > 0
        ? Math.round(s.completed_lectures / total_lectures * 100) : 0;

      // Thanh tiến độ bài giảng
      const lectureCell = `
        <div class="flex items-center gap-2">
          <div class="flex-grow bg-surface-low rounded-full h-1.5 min-w-[60px]">
            <div class="bg-secondary h-1.5 rounded-full" style="width:${progressPct}%"></div>
          </div>
          <span class="text-xs text-on-surface-variant whitespace-nowrap">${s.completed_lectures}/${total_lectures} (${progressPct}%)</span>
        </div>`;

      // Nội dung hàng mở rộng — bảng điểm từng bài kiểm tra
      const done   = s.tests.filter(t => t.score !== null).length;
      const passed = s.tests.filter(t => t.passed).length;

      const scoreInner = tests.length === 0
        ? '<p class="text-xs text-on-surface-variant italic">Khóa học chưa có bài kiểm tra.</p>'
        : `<div class="flex flex-wrap items-center gap-2">
            ${s.tests.map((t, i) => {
              const title = esc(tests[i]?.title || ('Bài ' + (i+1)));
              if (t.score === null)
                return `<span class="px-2.5 py-1 rounded-lg text-xs font-medium bg-surface-low text-on-surface-variant border border-outline-variant/30" title="${title}">${title}: —</span>`;
              return t.passed
                ? `<span class="px-2.5 py-1 rounded-lg text-xs font-semibold bg-green-100 text-green-700 border border-green-200" title="${title}">${title}: ${t.score}% ✓</span>`
                : `<span class="px-2.5 py-1 rounded-lg text-xs font-semibold bg-red-100 text-error border border-red-200" title="${title}">${title}: ${t.score}% ✗</span>`;
            }).join('')}
            <span class="text-xs text-on-surface-variant ml-1">(${done}/${tests.length} đã làm · <span class="text-green-600 font-semibold">${passed} đạt</span>)</span>
           </div>`;

      const hasTests = tests.length > 0;
      const btnId    = `btn-sc-${si}`;
      const rowId    = `row-sc-${si}`;

      return `
        <tr class="hover:bg-surface-low/40 transition-colors">
          <td class="px-4 py-3">
            <p class="text-sm font-semibold text-on-surface">${esc(s.name)}</p>
            <p class="text-xs text-on-surface-variant">${esc(s.email)}</p>
          </td>
          <td class="px-4 py-3">${statusBadge(s.status)}</td>
          <td class="px-4 py-3">${lectureCell}</td>
          <td class="px-4 py-3 text-center">
            ${hasTests
              ? `<button id="${btnId}" onclick="gvToggleScores('${rowId}','${btnId}')"
                   class="inline-flex items-center gap-1.5 px-3 py-1.5 bg-secondary/10 hover:bg-secondary/20 text-secondary text-xs font-semibold rounded-xl transition-colors">
                   Xem điểm
                   <svg id="${btnId}-arrow" class="w-3 h-3 transition-transform" viewBox="0 0 12 12" fill="currentColor">
                     <path d="M6 8L1 3h10z"/>
                   </svg>
                 </button>`
              : `<span class="text-xs text-on-surface-variant">—</span>`}
          </td>
        </tr>
        <tr id="${rowId}" class="hidden">
          <td colspan="4" class="px-6 py-4 bg-blue-50/40 border-b border-outline-variant/10">
            ${scoreInner}
          </td>
        </tr>`;
    }).join('');

    tableEl.innerHTML = `
      <table class="w-full text-sm min-w-[640px]" style="table-layout:fixed">
        <colgroup>
          <col style="width:200px">
          <col style="width:120px">
          <col>
          <col style="width:120px">
        </colgroup>
        <thead class="bg-surface-low">
          <tr>
            <th class="text-left px-4 py-3 text-xs font-semibold text-on-surface-variant uppercase tracking-wide">Học sinh</th>
            <th class="text-left px-4 py-3 text-xs font-semibold text-on-surface-variant uppercase tracking-wide">Trạng thái</th>
            <th class="text-left px-4 py-3 text-xs font-semibold text-on-surface-variant uppercase tracking-wide">Tiến độ bài giảng</th>
            <th class="text-center px-4 py-3 text-xs font-semibold text-on-surface-variant uppercase tracking-wide">Điểm</th>
          </tr>
        </thead>
        <tbody>${rows}</tbody>
      </table>`;
  } catch { tableEl.innerHTML = '<div class="px-5 py-10 text-center text-sm text-error">Không thể kết nối server</div>'; }
}
