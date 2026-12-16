// ── Soạn khóa học: bài giảng theo tuần, tài liệu, bài kiểm tra, thông tin chung, gửi duyệt ──
let _ceCourseId = null;
let _ceOutline = null;
let _ceCategories = null;
const SKILL_VI = { Listening: 'Nghe', Reading: 'Đọc', Writing: 'Viết', Speaking: 'Nói', Grammar: 'Ngữ pháp', Vocabulary: 'Từ vựng' };

const ceLectures = () => _ceOutline?.lectures || [];
const ceFindLecture = id => ceLectures().find(l => l.id === id) || null;
const ceFindTest = id => ceLectures().flatMap(l => l.tests).concat(_ceOutline?.unattached.tests || []).find(t => t.id === id) || null;

async function openCourseEditor(courseId) {
  _ceCourseId = Number(courseId);
  _ceOutline = null;
  showSection('course-edit');
  if (location.hash !== '#course-' + courseId) history.replaceState(null, '', '#course-' + courseId);
  document.getElementById('ce-title').textContent = 'Đang tải...';
  document.getElementById('ce-curriculum').innerHTML = '';
  await refreshCourseEditor(true);
}

// fillForm = true: điền lại form thông tin (lần mở đầu hoặc sau khi lưu); các lần làm mới khác giữ nội dung đang gõ
async function refreshCourseEditor(fillForm = false) {
  if (!_ceCourseId || !document.getElementById('section-course-edit').classList.contains('active')) return;
  try {
    const json = await (await fetch(`/api/gv/courses/${_ceCourseId}/outline`, { credentials: 'include' })).json();
    if (!json.success) { showToast(json.message || 'Không tải được khóa học', 'error'); showSection('courses'); return; }
    _ceOutline = json.data;
    if (fillForm && !_ceCategories) {
      const cats = await (await fetch('/api/admin/categories', { credentials: 'include' })).json();
      _ceCategories = cats.success ? cats.data : [];
    }
    renderCourseEditor(fillForm);
  } catch { showToast('Không thể kết nối server.', 'error'); }
}

function renderCourseEditor(fillForm) {
  const { course, lectures, unattached, stats, checklist } = _ceOutline;
  const pending = course.status === 'pending';
  const published = ['active', 'locked'].includes(course.status);

  document.getElementById('ce-title').textContent = course.title;
  document.getElementById('ce-status').innerHTML = courseStatusBadge(course.status);
  document.getElementById('ce-meta').textContent = [
    course.category_name || 'Chưa chọn danh mục',
    Number(course.price) ? Number(course.price).toLocaleString('vi-VN') + 'đ' : 'Miễn phí',
    course.student_count ? course.student_count + ' học viên' : null,
  ].filter(Boolean).join(' · ');
  document.getElementById('ce-preview').href = `course-detail.html?id=${course.id}`;

  const banner = (cls, iconName, html) => `<div class="flex items-start gap-3 rounded-2xl px-4 py-3 text-sm ${cls}"><span class="material-symbols-outlined shrink-0">${iconName}</span><div>${html}</div></div>`;
  document.getElementById('ce-banner').innerHTML = {
    draft: banner('bg-blue-50 text-on-surface', 'edit_note', 'Đây là <strong>bản nháp</strong>, học viên chưa thấy. Soạn đủ nội dung theo danh sách <em>Điều kiện gửi duyệt</em> rồi bấm Gửi duyệt.'),
    rejected: banner('bg-red-50 text-red-900', 'feedback', `<p class="font-semibold">Admin yêu cầu chỉnh sửa${course.reviewed_at ? ' (' + fmtDateVN(course.reviewed_at) + ')' : ''}:</p>
      <p class="whitespace-pre-line mt-1">${esc(course.reject_reason || '')}</p><p class="mt-1 text-xs">Sửa theo góp ý rồi bấm Gửi duyệt lại.</p>`),
    pending: banner('bg-amber-50 text-amber-900', 'hourglass_top', `Đã gửi duyệt ngày ${fmtDateVN(course.submitted_at)}. Trong lúc admin xem, nội dung được khóa lại để không thay đổi. Cần sửa thì bấm <strong>Rút yêu cầu duyệt</strong>.`),
    active: banner('bg-green-50 text-green-900', 'verified', 'Khóa học đang hiển thị cho học viên. Bạn vẫn thêm được bài giảng mới; học phí và danh mục do admin điều chỉnh.'),
    locked: banner('bg-gray-100 text-gray-800', 'lock', 'Admin đang tạm khóa khóa học nên học viên không thấy. Liên hệ admin để biết lý do.'),
  }[course.status] || '';

  // Thông tin chung
  const setVal = (id, value) => { document.getElementById(id).value = value ?? ''; };
  if (fillForm) {
    document.getElementById('ce-f-category').innerHTML = '<option value="">-- Chọn danh mục --</option>'
      + (_ceCategories || []).map(c => `<option value="${c.id}">${esc(c.name)}</option>`).join('');
    setVal('ce-f-title', course.title);
    setVal('ce-f-category', course.category_id || '');
    setVal('ce-f-price', Number(course.price) || '');
    setVal('ce-f-level', course.level || 'Cơ bản');
    setVal('ce-f-band-from', course.band_from);
    setVal('ce-f-band-to', course.band_to);
    setVal('ce-f-desc', course.description);
    setVal('ce-f-objectives', (course.objectives_list || []).join('\n'));
    document.getElementById('ce-desc-count').textContent = (course.description || '').trim().length;
    document.getElementById('ce-info-error').classList.add('hidden');
  }
  ['ce-f-title', 'ce-f-level', 'ce-f-band-from', 'ce-f-band-to', 'ce-f-desc', 'ce-f-objectives', 'ce-save-info']
    .forEach(id => { document.getElementById(id).disabled = pending; });
  ['ce-f-category', 'ce-f-price'].forEach(id => { document.getElementById(id).disabled = pending || published; });
  document.getElementById('ce-locked-hint').classList.toggle('hidden', !published);

  // Điều kiện gửi duyệt
  document.getElementById('ce-checklist').innerHTML = checklist.items.map(item => {
    const state = item.ok ? ['check_circle', 'text-green-600'] : item.required === false ? ['info', 'text-amber-500'] : ['radio_button_unchecked', 'text-error'];
    return `
      <li class="flex items-start gap-2">
        <span class="material-symbols-outlined text-xl shrink-0 ${state[1]}" style="font-variation-settings:'FILL' ${item.ok ? 1 : 0}">${state[0]}</span>
        <div class="min-w-0">
          <p class="text-sm ${item.ok ? 'text-on-surface' : 'font-semibold text-on-surface'}">${esc(item.label)}${item.required === false ? ' <span class="text-xs font-normal text-on-surface-variant">(không bắt buộc)</span>' : ''}</p>
          ${item.hint ? `<p class="text-xs text-on-surface-variant break-words">${esc(item.hint)}</p>` : ''}
        </div>
      </li>`;
  }).join('');
  const missing = checklist.items.filter(i => !i.ok && i.required !== false).length;
  const submitBox = document.getElementById('ce-submit');
  if (['draft', 'rejected'].includes(course.status)) {
    submitBox.innerHTML = `
      <button type="button" onclick="submitCourseForReview(this)" ${checklist.ready ? '' : 'disabled'}
        class="w-full flex items-center justify-center gap-2 py-2.5 bg-primary text-white text-sm font-semibold rounded-xl hover:opacity-90 disabled:opacity-40 disabled:cursor-not-allowed">
        <span class="material-symbols-outlined text-base">send</span>${course.status === 'rejected' ? 'Gửi duyệt lại' : 'Gửi duyệt'}
      </button>
      <p class="text-xs text-center mt-2 ${checklist.ready ? 'text-green-700' : 'text-on-surface-variant'}">
        ${checklist.ready ? 'Đã đủ điều kiện. Admin sẽ xem toàn bộ nội dung trước khi công khai.' : `Còn ${missing} mục bắt buộc chưa đạt.`}
      </p>`;
  } else if (pending) {
    submitBox.innerHTML = `
      <button type="button" onclick="withdrawCourse(this)" class="w-full py-2.5 border border-outline-variant text-sm font-semibold rounded-xl hover:bg-surface-low">Rút yêu cầu duyệt</button>
      <p class="text-xs text-center text-on-surface-variant mt-2">Rút về bản nháp để sửa, sau đó gửi duyệt lại.</p>`;
  } else {
    submitBox.innerHTML = `<p class="text-sm text-green-700 bg-green-50 rounded-xl px-3 py-2">${course.status === 'active' ? 'Đã duyệt' : 'Đã từng được duyệt'}${course.published_at ? ' ngày ' + fmtDateVN(course.published_at) : ''}.</p>`;
  }

  // Hạn nộp
  document.getElementById('ce-schedule').textContent = course.due_weekday
    ? `${EngProDeadline.WEEKDAYS[course.due_weekday]} lúc ${String(course.due_time).slice(0, 5)} hằng tuần. Hạn tính riêng cho từng học viên theo ngày vào khóa.`
    : 'Chưa đặt. Nếu đặt, nhớ xếp tuần cho từng bài giảng.';
  const scheduleBtn = document.getElementById('ce-schedule-btn');
  scheduleBtn.textContent = course.due_weekday ? 'Đổi' : 'Đặt';
  scheduleBtn.disabled = pending;

  const parts = [`${stats.lectures} bài giảng`, `${stats.videos} video`];
  if (stats.video_seconds) parts.push(EngProMedia.fmtDuration(stats.video_seconds));
  parts.push(`${stats.materials} tài liệu`, `${stats.tests} bài kiểm tra (${stats.questions} câu)`);
  document.getElementById('ce-stats').textContent = parts.join(' · ');
  document.getElementById('ce-add-lecture').disabled = pending;
  renderCourseCurriculum(lectures, unattached, pending);
}

function renderCourseCurriculum(lectures, unattached, locked) {
  const box = document.getElementById('ce-curriculum');
  if (!lectures.length) {
    box.innerHTML = `
      <div class="border-2 border-dashed border-outline-variant/60 rounded-2xl p-8 text-center">
        <span class="material-symbols-outlined text-4xl text-outline-variant">video_library</span>
        <p class="font-semibold text-primary mt-2">Chưa có bài giảng</p>
        <p class="text-sm text-on-surface-variant mt-1">Thêm bài giảng đầu tiên, tải video hoặc tài liệu và tạo bài kiểm tra cho bài đó.</p>
      </div>`;
    return;
  }
  const groups = new Map();
  lectures.forEach(l => {
    const key = l.week_number || 0;
    if (!groups.has(key)) groups.set(key, []);
    groups.get(key).push(l);
  });
  const keys = [...groups.keys()].sort((a, b) => (a || 999) - (b || 999));
  let html = keys.map(week => `
    <div>
      <p class="text-xs font-bold uppercase tracking-wider text-on-surface-variant mb-2">${week ? 'Tuần ' + week : 'Chưa xếp tuần'} · ${groups.get(week).length} bài</p>
      <div class="space-y-3">${groups.get(week).map(l => ceLectureCard(l, locked)).join('')}</div>
    </div>`).join('');
  if (unattached.materials.length || unattached.tests.length) {
    html += `
      <div class="border border-amber-200 bg-amber-50/60 rounded-xl p-4">
        <p class="text-sm font-semibold text-amber-900 mb-2">Chưa gắn với bài giảng nào</p>
        ${unattached.materials.length ? `<ul class="space-y-1.5">${unattached.materials.map(m => ceMaterialRow(m, locked)).join('')}</ul>` : ''}
        ${unattached.tests.length ? `<ul class="space-y-2 mt-2">${unattached.tests.map(t => ceTestRow(t, locked)).join('')}</ul>` : ''}
      </div>`;
  }
  box.innerHTML = html;
}

const CE_BTN = 'text-xs font-semibold hover:underline disabled:opacity-40 disabled:no-underline disabled:cursor-not-allowed';

function ceLectureCard(l, locked) {
  const dis = locked ? 'disabled' : '';
  const empty = !l.has_video && !l.materials.length;
  return `
    <div class="border ${empty ? 'border-error/40' : 'border-outline-variant/40'} rounded-xl p-3 md:p-4">
      <div class="flex flex-wrap items-start gap-3">
        <span class="material-symbols-outlined text-2xl ${l.has_video ? 'text-secondary' : 'text-outline'}">${l.has_video ? 'play_circle' : 'article'}</span>
        <div class="flex-1 min-w-[10rem]">
          <p class="font-semibold text-sm text-on-surface break-words">${esc(l.title)}</p>
          <p class="text-xs text-on-surface-variant mt-0.5">
            ${esc(SKILL_VI[l.skill] || l.skill)} · ${l.has_video ? 'Video ' + EngProMedia.fmtDuration(l.video_duration) : 'Chưa có video'}
            ${empty ? ' · <span class="text-error font-semibold">cần video hoặc tài liệu</span>' : ''}
          </p>
        </div>
        <select onchange="setLectureWeek(${l.id}, this)" ${dis} aria-label="Tuần học của bài giảng"
          class="text-xs border border-outline-variant/60 rounded-lg px-2 py-1 bg-white focus:outline-none focus:border-secondary disabled:bg-surface-low">
          ${weekOptions(l.week_number)}
        </select>
      </div>
      <div class="flex flex-wrap gap-x-4 gap-y-2 mt-3 sm:pl-9">
        ${l.has_video ? `<button type="button" onclick="previewLectureVideo(${l.id})" class="${CE_BTN} text-secondary">Xem video</button>` : ''}
        <button type="button" onclick="pickVideoForLecture(${l.id})" ${dis} class="${CE_BTN} text-secondary">${l.has_video ? 'Thay video' : 'Tải video lên'}</button>
        ${l.has_video ? `<button type="button" onclick="deleteLectureVideo(${l.id})" ${dis} class="${CE_BTN} text-error">Gỡ video</button>` : ''}
        <button type="button" onclick="ceAddMaterial(${l.id})" ${dis} class="${CE_BTN} text-secondary">+ Tài liệu</button>
        <button type="button" onclick="ceAddTest(${l.id})" ${dis} class="${CE_BTN} text-secondary">+ Bài kiểm tra</button>
        <button type="button" onclick="deleteGVLecture(${l.id})" ${dis} class="${CE_BTN} text-error sm:ml-auto">Xóa bài giảng</button>
      </div>
      ${l.materials.length ? `<ul class="mt-3 sm:pl-9 space-y-1.5">${l.materials.map(m => ceMaterialRow(m, locked)).join('')}</ul>` : ''}
      ${l.tests.length ? `<ul class="mt-3 sm:pl-9 space-y-2">${l.tests.map(t => ceTestRow(t, locked)).join('')}</ul>` : ''}
    </div>`;
}

function ceMaterialRow(m, locked) {
  return `
    <li class="flex items-center gap-2 text-xs min-w-0">
      <span class="material-symbols-outlined text-base text-on-surface-variant">attach_file</span>
      <a href="/${esc(m.filepath)}" class="truncate text-on-surface hover:text-secondary hover:underline">${esc(m.filename)}</a>
      <span class="shrink-0 text-on-surface-variant">${m.filesize ? EngProMedia.fmtSize(m.filesize) : ''}</span>
      <button type="button" onclick="deleteGVMaterial(${m.id})" ${locked ? 'disabled' : ''} class="${CE_BTN} text-error ml-auto shrink-0">Xóa</button>
    </li>`;
}

function ceTestRow(t, locked) {
  const dis = locked ? 'disabled' : '';
  return `
    <li class="flex flex-wrap items-center gap-x-3 gap-y-1 bg-surface-low rounded-lg px-3 py-2 text-xs">
      <span class="material-symbols-outlined text-base text-secondary">quiz</span>
      <span class="font-semibold text-on-surface break-words">${esc(t.title)}</span>
      <span class="${t.question_count ? 'text-on-surface-variant' : 'text-error font-semibold'}">${t.question_count} câu${t.question_count ? '' : ' (cần thêm câu hỏi)'}</span>
      <span class="text-on-surface-variant">đạt ${t.pass_percent}% · ${t.duration_minutes ? t.duration_minutes + ' phút' : 'không giới hạn giờ'}</span>
      <span class="flex flex-wrap gap-3 sm:ml-auto">
        <button type="button" onclick="openGVQuestionsModal(${t.id}, this.dataset.title)" data-title="${esc(t.title)}" class="${CE_BTN} text-secondary">${locked ? 'Xem câu hỏi' : 'Soạn câu hỏi'}</button>
        <button type="button" onclick="openTestModal(${t.id})" ${dis} class="${CE_BTN} text-on-surface-variant">Cài đặt</button>
        <button type="button" onclick="openTestStats(${t.id}, this.dataset.title)" data-title="${esc(t.title)}" class="${CE_BTN} text-secondary">Thống kê</button>
        <button type="button" onclick="deleteGVTest(${t.id})" ${dis} class="${CE_BTN} text-error">Xóa</button>
      </span>
    </li>`;
}

// Mở hộp thoại thêm bài giảng / tài liệu / bài kiểm tra với khóa học (và bài giảng) chọn sẵn
async function cePrefill(prefix, lectureId) {
  await _selectsLoading;
  document.getElementById(prefix + '-course-select').value = String(_ceCourseId);
  if (lectureId !== undefined) {
    await loadLectureOptions(prefix);
    document.getElementById(prefix + '-lecture-select').value = String(lectureId);
  }
}
function ceAddLecture() {
  openModal('modal-lecture');
  const weeks = ceLectures().map(l => l.week_number || 0);
  document.getElementById('lec-week').value = weeks.length ? String(Math.max(...weeks) || '') : '1';
  cePrefill('lecture');
}
function ceAddMaterial(lectureId) { openModal('modal-material'); cePrefill('material', lectureId); }
function ceAddTest(lectureId) { openTestModal(); cePrefill('test', lectureId); }

document.getElementById('ce-f-desc').addEventListener('input', e => {
  document.getElementById('ce-desc-count').textContent = e.target.value.trim().length;
});

async function saveCourseInfo() {
  const course = _ceOutline.course;
  const errorEl = document.getElementById('ce-info-error');
  const val = id => document.getElementById(id).value;
  const body = {
    title: val('ce-f-title').trim(), level: val('ce-f-level'),
    band_from: val('ce-f-band-from').trim(), band_to: val('ce-f-band-to').trim(),
    description: val('ce-f-desc'), objectives: val('ce-f-objectives'),
  };
  if (!['active', 'locked'].includes(course.status)) {
    body.category_id = val('ce-f-category') || null;
    body.price = val('ce-f-price') || 0;
  }
  if (!body.title) { errorEl.textContent = 'Nhập tên khóa học.'; errorEl.classList.remove('hidden'); return; }
  const btn = document.getElementById('ce-save-info');
  btn.disabled = true;
  try {
    const json = await (await fetch('/api/gv/courses/' + course.id, {
      method: 'PUT', credentials: 'include', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body),
    })).json();
    if (!json.success) { errorEl.textContent = json.message || 'Không lưu được'; errorEl.classList.remove('hidden'); return; }
    errorEl.classList.add('hidden');
    showToast('Đã lưu thông tin khóa học', 'success');
    await refreshCourseEditor(true);
  } catch { errorEl.textContent = 'Không thể kết nối server.'; errorEl.classList.remove('hidden'); }
  finally { btn.disabled = _ceOutline?.course.status === 'pending'; }
}

async function submitCourseForReview(btn) {
  if (!confirm('Gửi khóa học cho admin duyệt? Trong lúc chờ duyệt bạn tạm thời không sửa được nội dung.')) return;
  btn.disabled = true;
  try {
    const res = await fetch(`/api/gv/courses/${_ceCourseId}/submit`, { method: 'POST', credentials: 'include' });
    const json = await res.json();
    if (!json.success) {
      showToast(json.message || 'Không gửi được', 'error');
      if (json.data?.checklist) { _ceOutline.checklist = json.data.checklist; renderCourseEditor(false); }
      else btn.disabled = false;
      return;
    }
    showToast('Đã gửi khóa học cho admin duyệt', 'success');
    await refreshCourseEditor(true);
    loadGVCourses();
  } catch { showToast('Không thể kết nối server.', 'error'); btn.disabled = false; }
}

async function withdrawCourse(btn) {
  if (!confirm('Rút yêu cầu duyệt và đưa khóa học về bản nháp?')) return;
  btn.disabled = true;
  try {
    const json = await (await fetch(`/api/gv/courses/${_ceCourseId}/withdraw`, { method: 'POST', credentials: 'include' })).json();
    if (!json.success) { showToast(json.message || 'Không rút được', 'error'); btn.disabled = false; return; }
    showToast('Đã rút yêu cầu duyệt, khóa học trở về bản nháp', 'success');
    await refreshCourseEditor(true);
    loadGVCourses();
  } catch { showToast('Không thể kết nối server.', 'error'); btn.disabled = false; }
}

// Giới thiệu giảng viên: lưu cùng họ tên, số điện thoại hiện có (route hồ sơ yêu cầu gửi đủ)
let _gvProfile = null;
async function loadTeacherBio() {
  try {
    const json = await (await fetch('/api/user/profile', { credentials: 'include' })).json();
    if (!json.success) return;
    _gvProfile = json.data;
    document.getElementById('ce-bio').value = _gvProfile.bio || '';
  } catch {}
}
async function saveTeacherBio(btn) {
  if (!_gvProfile) await loadTeacherBio();
  if (!_gvProfile) { showToast('Không tải được hồ sơ', 'error'); return; }
  btn.disabled = true;
  try {
    const bio = document.getElementById('ce-bio').value;
    const json = await (await fetch('/api/user/profile', {
      method: 'PUT', credentials: 'include', headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ name: _gvProfile.name, phone: _gvProfile.phone, bio }),
    })).json();
    if (!json.success) { showToast(json.message || 'Không lưu được', 'error'); return; }
    _gvProfile.bio = bio.trim();
    showToast('Đã lưu phần giới thiệu', 'success');
  } catch { showToast('Không thể kết nối server.', 'error'); }
  finally { btn.disabled = false; }
}
loadTeacherBio();

// Địa chỉ #course-ID (từ thông báo được duyệt hoặc bị từ chối) mở thẳng trang soạn khóa học
function openCourseFromHash() {
  if (location.hash === '#students') { showSection('students'); return; } // từ thông báo học viên học xong
  const m = location.hash.match(/^#course-(\d+)$/);
  if (m && Number(m[1]) !== (_ceOutline?.course.id)) openCourseEditor(Number(m[1]));
}
window.addEventListener('hashchange', openCourseFromHash);
