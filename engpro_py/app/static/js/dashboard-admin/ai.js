// ── Trợ lý AI và đề Writing ─────────────────────────────────
const AI_ERROR_LABELS = {
  not_configured: 'Chưa cấu hình khóa API', invalid_key: 'Khóa API không hợp lệ', quota: 'Hết hạn mức của Gemini',
  blocked: 'AI từ chối trả lời', incomplete: 'Câu trả lời bị cắt', bad_output: 'Sai định dạng', unavailable: 'Không kết nối được',
};
const AI_FEATURE_ICONS = { explain: 'lightbulb', insights: 'insights', ask: 'chat', writing: 'edit_note', generate: 'quiz' };
const fmtInt = n => Number(n || 0).toLocaleString('vi-VN');

async function loadAiUsage() {
  const grid = document.getElementById('ai-feature-grid');
  try {
    const json = await (await fetch('/api/admin/ai-usage', { credentials: 'include' })).json();
    if (!json.success) throw new Error(json.message);
    const d = json.data;
    const state = document.getElementById('ai-state');
    state.textContent = d.enabled ? `Đang bật · ${d.model}` : 'Chưa bật';
    state.className = `px-3 py-1 rounded-full text-xs font-semibold ${d.enabled ? 'bg-green-50 text-green-700' : 'bg-amber-50 text-amber-800'}`;
    document.getElementById('ai-off-hint').classList.toggle('hidden', d.enabled);
    const totalEl = document.getElementById('ai-total');
    totalEl.textContent = d.daily_total
      ? `Cả hệ thống hôm nay: ${fmtInt(d.total_today)}/${fmtInt(d.daily_total)} lượt`
      : `Cả hệ thống hôm nay: ${fmtInt(d.total_today)} lượt, chưa đặt trần`;
    totalEl.classList.toggle('text-error', !!d.daily_total && d.total_today >= d.daily_total * 0.8);
    grid.innerHTML = d.features.map(f => `
      <div class="bg-white rounded-2xl border border-outline-variant/40 p-4">
        <div class="flex items-center gap-2 mb-3">
          <span class="material-symbols-outlined text-xl text-secondary" aria-hidden="true">${AI_FEATURE_ICONS[f.feature] || 'auto_awesome'}</span>
          <p class="text-sm font-semibold text-on-surface first-letter:uppercase">${esc(f.label)}</p>
        </div>
        <p class="text-2xl font-bold text-primary tabular-nums">${fmtInt(f.calls)}<span class="text-xs font-semibold text-on-surface-variant ml-1">lượt / 30 ngày</span></p>
        <p class="text-xs text-on-surface-variant mt-1">Hôm nay ${fmtInt(f.today)} lượt · ${fmtInt(f.users)} người dùng</p>
        <p class="text-xs text-on-surface-variant">Giới hạn ${f.daily_limit} lượt mỗi người mỗi ngày</p>
        ${f.feature === 'explain' ? `<p class="text-xs text-on-surface-variant">Dùng lại lời giải đã lưu ${fmtInt(f.cached)} lần</p>` : ''}
        ${f.feature === 'ask' && f.guarded ? `<p class="text-xs text-amber-700">${fmtInt(f.guarded)} lượt xin đáp án bị chặn</p>` : ''}
        ${f.errors ? `<p class="text-xs text-error mt-1">${fmtInt(f.errors)} lượt lỗi</p>` : ''}
        <p class="text-[11px] text-on-surface-variant mt-2">${fmtInt(Number(f.input_tokens) + Number(f.output_tokens))} token</p>
      </div>`).join('');
    document.getElementById('ai-errors').classList.toggle('hidden', !d.recent_errors.length);
    document.getElementById('ai-errors-list').innerHTML = d.recent_errors.map(e => `
      <li class="flex flex-wrap items-center justify-between gap-2 py-2">
        <span><span class="font-semibold text-error">${esc(AI_ERROR_LABELS[e.error_code] || e.error_code)}</span>
          <span class="text-on-surface-variant"> khi ${esc(d.features.find(f => f.feature === e.feature)?.label || e.feature)}${e.user_name ? ' · ' + esc(e.user_name) : ''}</span></span>
        <span class="text-xs text-on-surface-variant">${new Date(e.created_at).toLocaleString('vi-VN')}</span>
      </li>`).join('');
  } catch {
    grid.innerHTML = '<p class="text-sm text-error">Không tải được số liệu AI</p>';
  }
}
