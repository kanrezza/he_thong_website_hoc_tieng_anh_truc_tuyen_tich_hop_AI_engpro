let _gvResults = [];

// ── GV Results ───────────────────────────────────────────

async function loadGVResults() {
  const tbody = document.getElementById('results-tbody');
  tbody.innerHTML = '<tr><td colspan="6" class="px-5 py-10 text-center text-sm text-on-surface-variant">Đang tải...</td></tr>';
  ['res-total','res-avg','res-pass-rate','res-fail'].forEach(id => { document.getElementById(id).textContent = '...'; });
  try {
    const res  = await fetch('/api/gv/results', { credentials: 'include' });
    const json = await res.json();
    if (!json.success) return;
    _gvResults = json.data || [];
    // populate course filter
    const sel = document.getElementById('res-filter-course');
    const seen = new Set();
    sel.innerHTML = '<option value="">Tất cả khóa học</option>';
    _gvResults.forEach(r => {
      if (r.course_id && !seen.has(r.course_id)) {
        seen.add(r.course_id);
        sel.innerHTML += `<option value="${r.course_id}">${esc(r.course_title || r.course_id)}</option>`;
      }
    });
    renderGVResults(_gvResults);
  } catch {
    tbody.innerHTML = '<tr><td colspan="6" class="px-5 py-10 text-center text-sm text-error">Không thể tải dữ liệu</td></tr>';
  }
}

function renderGVResults(list) {
  const tbody = document.getElementById('results-tbody');
  const total = list.length;
  const passed = list.filter(r => r.passed).length;
  const avgScore = total ? Math.round(list.reduce((s, r) => s + parseFloat(r.score || 0), 0) / total) : null;
  document.getElementById('res-total').textContent     = total;
  document.getElementById('res-avg').textContent       = avgScore != null ? avgScore + '%' : '—';
  document.getElementById('res-pass-rate').textContent = total ? Math.round(passed / total * 100) + '%' : '—';
  document.getElementById('res-fail').textContent      = total - passed;
  if (!list.length) {
    tbody.innerHTML = '<tr><td colspan="6" class="px-5 py-12 text-center text-sm text-on-surface-variant">Chưa có kết quả bài kiểm tra nào.</td></tr>';
    return;
  }
  tbody.innerHTML = list.map(r => `
    <tr class="hover:bg-surface-low/50 transition-colors result-row"
        data-name="${esc((r.student_name||'').toLowerCase())}" data-test="${esc((r.test_title||'').toLowerCase())}">
      <td class="px-5 py-3.5">
        <p class="font-semibold text-on-surface text-sm">${esc(r.student_name)}</p>
        <p class="text-xs text-on-surface-variant">${esc(r.student_email)}</p>
      </td>
      <td class="px-5 py-3.5 text-sm text-on-surface-variant">${esc(r.course_title)}</td>
      <td class="px-5 py-3.5 text-sm text-on-surface">${esc(r.test_title)}</td>
      <td class="px-5 py-3.5 text-sm font-semibold ${r.passed ? 'text-green-700' : 'text-error'}">${r.score}%</td>
      <td class="px-5 py-3.5">
        ${r.passed
          ? '<span class="px-2 py-0.5 bg-green-100 text-green-700 rounded text-xs font-semibold">Đạt</span>'
          : '<span class="px-2 py-0.5 bg-red-100 text-error rounded text-xs font-semibold">Không đạt</span>'}
      </td>
      <td class="px-5 py-3.5 text-xs text-on-surface-variant">
        ${new Date(r.submitted_at).toLocaleDateString('vi-VN')}
        ${r.due_at ? (r.is_late
          ? `<span class="block w-fit mt-1 px-2 py-0.5 bg-red-100 text-error rounded text-[11px] font-semibold" title="Hạn: ${EngProDeadline.format(r.due_at)}">Nộp muộn</span>`
          : `<span class="block w-fit mt-1 px-2 py-0.5 bg-green-50 text-green-700 rounded text-[11px] font-semibold" title="Hạn: ${EngProDeadline.format(r.due_at)}">Đúng hạn</span>`) : ''}
      </td>
    </tr>`).join('');
}

function filterGVResults() {
  const term = (document.getElementById('res-search')?.value || '').toLowerCase().trim();
  const cid  = document.getElementById('res-filter-course')?.value || '';
  const filtered = _gvResults.filter(r =>
    (!cid  || String(r.course_id) === cid) &&
    (!term || (r.student_name || '').toLowerCase().includes(term) ||
              (r.test_title   || '').toLowerCase().includes(term))
  );
  renderGVResults(filtered);
}

// Toggle hàng điểm học sinh
function gvToggleScores(rowId, btnId) {
  const row   = document.getElementById(rowId);
  const arrow = document.getElementById(btnId + '-arrow');
  const open  = !row.classList.contains('hidden');
  row.classList.toggle('hidden', open);
  if (arrow) arrow.style.transform = open ? '' : 'rotate(180deg)';
}
