// Trang có hai màn: viết bài (#write-box) và kết quả (#result-box), máy chủ dựng sẵn theo địa chỉ.
const $ = id => document.getElementById(id);
const countWords = text => (String(text).trim().match(/[A-Za-zÀ-ỹ0-9]+(?:['’-][A-Za-zÀ-ỹ0-9]+)*/g) || []).length;
const MIN_WORDS_TO_GRADE = 30;
const storage = {
  get(key) { try { return localStorage.getItem(key); } catch { return null; } },
  set(key, value) { try { localStorage.setItem(key, value); } catch {} },
  remove(key) { try { localStorage.removeItem(key); } catch {} },
};

if ($('write-box')) setupWriting();
else watchGrading();

// ── Màn viết bài ──────────────────────────────────────────
function setupWriting() {
  const { promptId, enabled } = $('write-box').dataset;
  const minWords = Number($('write-box').dataset.minWords);
  const timeLimit = Number($('write-box').dataset.timeMinutes) * 60;
  const draftKey = 'engpro_writing_draft_' + promptId;
  const essay = $('essay');
  let startedAt = null;

  function updateCount() {
    const words = countWords(essay.value);
    $('word-count').textContent = words;
    $('word-count').className = `tabular-nums ${words >= minWords ? 'text-green-700' : 'text-on-surface'}`;
    $('btn-submit').disabled = enabled !== '1' || words < MIN_WORDS_TO_GRADE;
  }
  function tick() {
    const sec = Math.floor((Date.now() - startedAt) / 1000);
    $('timer').textContent = `${String(Math.floor(sec / 60)).padStart(2, '0')}:${String(sec % 60).padStart(2, '0')}`;
    $('timer').parentElement.classList.toggle('text-error', timeLimit > 0 && sec > timeLimit);
  }

  essay.value = storage.get(draftKey) || '';
  updateCount();
  essay.addEventListener('input', () => {
    if (!startedAt) { startedAt = Date.now(); setInterval(tick, 1000); }
    storage.set(draftKey, essay.value);
    updateCount();
  });

  $('btn-submit').addEventListener('click', async () => {
    const words = countWords(essay.value);
    if (words < minWords && !confirm(`Bài viết mới có ${words} từ, dưới mức tối thiểu ${minWords} từ của đề nên sẽ bị trừ điểm. Vẫn nộp bài?`)) return;
    $('submit-error').classList.add('hidden');
    $('btn-submit').disabled = true;
    $('grading').classList.remove('hidden');
    try {
      const res = await fetch(`/api/writing/prompts/${promptId}/submit`, {
        method: 'POST', credentials: 'include', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ essay: essay.value }),
      });
      // Chưa đăng nhập: bài viết vẫn nằm trong bản nháp, đăng nhập xong quay lại đúng đề này
      if (res.status === 401) { location.href = 'login.html?next=' + encodeURIComponent('writing-task.html?id=' + promptId); return; }
      const json = await res.json();
      if (res.status === 403) throw new Error('Chỉ tài khoản học viên mới nộp bài chấm được.');
      if (!json.success) throw new Error(json.message);
      storage.remove(draftKey);
      location.replace('writing-task.html?submission=' + json.data.id);   // nút Quay lại không trở về ô viết trống
    } catch (e) {
      $('submit-error').textContent = e.message || 'Không nộp được bài, vui lòng thử lại';
      $('submit-error').classList.remove('hidden');
      $('grading').classList.add('hidden');
      updateCount();
    }
  });
}

// ── Màn kết quả ───────────────────────────────────────────
// Bài được chấm ở nền nên hỏi lại máy chủ vài giây một lần cho tới khi xong.
// Quá 2 phút thì dừng, học viên tải lại trang hoặc chờ thông báo.
function watchGrading(tries = 0) {
  if ($('result-box').dataset.status !== 'grading' || tries > 40) return;
  setTimeout(async () => {
    try { await refreshParts(['result-box']); } catch {}
    watchGrading(tries + 1);
  }, 3000);
}

document.addEventListener('click', async e => {
  if (e.target.id !== 'btn-regrade') return;
  e.target.disabled = true;
  $('grading').classList.remove('hidden');
  try {
    const json = await (await fetch(`/api/user/writing/${$('result-box').dataset.id}/regrade`, { method: 'POST', credentials: 'include' })).json();
    if (!json.success) throw new Error(json.message);
    await refreshParts(['result-box']);
    watchGrading();
  } catch (err) {
    $('regrade-error').textContent = err.message;
    $('regrade-error').classList.remove('hidden');
    e.target.disabled = false;
  } finally { $('grading').classList.add('hidden'); }
});
