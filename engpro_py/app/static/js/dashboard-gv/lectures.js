// ── GV Lectures ───────────────────────────────────────────
async function loadGVLectures() {
  const tbody = document.getElementById('lecture-tbody');
  tbody.innerHTML = '<tr><td colspan="7" class="px-5 py-10 text-center text-sm text-on-surface-variant">Đang tải...</td></tr>';
  try {
    const res  = await fetch('/api/gv/lectures', { credentials: 'include' });
    const json = await res.json();
    if (!json.success) return;
    _allLectures = json.data;
    // populate filter
    const sel = document.getElementById('lec-filter-course');
    const seen = new Set();
    sel.innerHTML = '<option value="">Tất cả khóa học</option>';
    _allLectures.forEach(l => {
      if (l.course_id && !seen.has(l.course_id)) {
        seen.add(l.course_id);
        sel.innerHTML += `<option value="${l.course_id}">${esc(l.course_title || l.course_id)}</option>`;
      }
    });
    renderGVLectures(_allLectures);
  } catch { tbody.innerHTML = '<tr><td colspan="7" class="px-5 py-10 text-center text-sm text-error">Không thể tải dữ liệu</td></tr>'; }
}

function filterGVLectures() {
  const cid = document.getElementById('lec-filter-course').value;
  renderGVLectures(cid ? _allLectures.filter(l => String(l.course_id) === cid) : _allLectures);
}

function renderGVLectures(list) {
  const tbody  = document.getElementById('lecture-tbody');
  const countEl = document.getElementById('lecture-count-label2');
  if (countEl) countEl.textContent = list.length + ' bài giảng';
  if (!list.length) {
    tbody.innerHTML = '<tr><td colspan="7" class="px-5 py-10 text-center text-sm text-on-surface-variant">Chưa có bài giảng nào.</td></tr>';
    return;
  }
  tbody.innerHTML = list.map(l => `
    <tr class="hover:bg-surface-low/50 transition-colors">
      <td class="px-5 py-3.5 text-sm font-semibold text-on-surface">${esc(l.title)}</td>
      <td class="px-5 py-3.5 text-sm text-on-surface-variant">${esc(l.course_title || '—')}</td>
      <td class="px-5 py-3.5">
        <span class="px-2 py-0.5 bg-blue-50 text-secondary rounded-full text-xs font-semibold">${esc(l.skill || '—')}</span>
      </td>
      <td class="px-5 py-3.5">
        <select onchange="setLectureWeek(${l.id}, this)" title="Bài giảng thuộc tuần nào (dùng để tính hạn nộp)"
          class="text-xs border border-outline-variant/60 rounded-lg px-2 py-1 bg-white focus:outline-none focus:border-secondary">
          ${weekOptions(l.week_number)}
        </select>
      </td>
      <td class="px-5 py-3.5">
        ${l.video_path
          ? `<div class="flex flex-col gap-1">
               <span class="inline-flex items-center gap-1 w-fit px-2 py-0.5 bg-green-50 text-green-700 rounded-full text-xs font-semibold">
                 <span class="material-symbols-outlined text-sm">check_circle</span>Đã có video
               </span>
               <span class="text-xs text-on-surface-variant">${[EngProMedia.fmtDuration(l.video_duration), EngProMedia.fmtSize(l.video_size)].filter(Boolean).join(' · ')}</span>
               <span class="flex gap-3 text-xs">
                 <button onclick="previewLectureVideo(${l.id})" class="text-secondary hover:underline">Xem</button>
                 <button onclick="pickVideoForLecture(${l.id})" class="text-secondary hover:underline">Thay</button>
                 <button onclick="deleteLectureVideo(${l.id})" class="text-error hover:underline">Gỡ</button>
               </span>
             </div>`
          : `<div class="flex flex-col gap-1">
               <span class="w-fit px-2 py-0.5 bg-amber-50 text-amber-700 rounded-full text-xs font-semibold">Chưa có video</span>
               <button onclick="pickVideoForLecture(${l.id})" class="w-fit text-xs text-secondary hover:underline">Tải video lên</button>
             </div>`}
      </td>
      <td class="px-5 py-3.5 text-sm text-on-surface-variant">${l.duration_minutes ? l.duration_minutes + ' phút' : '—'}</td>
      <td class="px-5 py-3.5">
        <button onclick="deleteGVLecture(${l.id})" class="text-xs text-error hover:underline">Xóa</button>
      </td>
    </tr>`).join('');
}

async function submitGVLecture() {
  const title    = document.getElementById('lec-title').value.trim();
  const courseId = document.getElementById('lecture-course-select').value;
  const skill    = document.getElementById('lec-skill').value;
  const duration = document.getElementById('lec-duration').value;
  const week     = document.getElementById('lec-week').value;
  const desc     = document.getElementById('lec-desc').value.trim();
  const errEl    = document.getElementById('lec-err');

  if (!title)    { errEl.textContent = 'Vui lòng nhập tiêu đề bài giảng.'; errEl.classList.remove('hidden'); return; }
  if (!courseId) { errEl.textContent = 'Vui lòng chọn khóa học.';           errEl.classList.remove('hidden'); return; }
  if (_pickedLectureVideo?.error) { errEl.textContent = _pickedLectureVideo.error; errEl.classList.remove('hidden'); return; }
  errEl.classList.add('hidden');

  const btn = document.getElementById('btn-submit-lecture');
  btn.disabled = true; btn.textContent = 'Đang lưu...';
  try {
    // Bước 1: tạo bài giảng
    const res  = await fetch('/api/gv/lectures', {
      method: 'POST', credentials: 'include',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ course_id: courseId, title, skill, duration_minutes: duration || null, week_number: week || null, description: desc }),
    });
    const json = await res.json();
    if (!json.success) { errEl.textContent = json.message || 'Thất bại.'; errEl.classList.remove('hidden'); return; }

    // Bước 2: tải video lên (nếu có chọn file)
    let uploadError = null;
    if (_pickedLectureVideo) {
      btn.textContent = 'Đang tải video...';
      const progressEl = document.getElementById('lec-upload-progress');
      progressEl.classList.remove('hidden');
      try {
        await uploadLectureVideo(json.data.id, _pickedLectureVideo.file, _pickedLectureVideo.duration, pct => {
          document.getElementById('lec-upload-pct').textContent = pct + '%';
          document.getElementById('lec-upload-bar').style.width = pct + '%';
        });
      } catch (e) { uploadError = e.message; }
    }

    closeModal('modal-lecture');
    resetLectureForm();
    if (uploadError) showToast('Đã tạo bài giảng nhưng chưa tải được video: ' + uploadError, 'warning');
    else showToast('Bài giảng đã được thêm!', 'success');
    loadGVLectures();
    refreshCourseEditor();
  } catch { errEl.textContent = 'Không thể kết nối server.'; errEl.classList.remove('hidden'); }
  finally { btn.disabled = false; btn.textContent = 'Lưu bài giảng'; }
}

function resetLectureForm() {
  ['lec-title', 'lec-duration', 'lec-week', 'lec-desc', 'lec-video-file'].forEach(id => document.getElementById(id).value = '');
  _pickedLectureVideo = null;
  document.getElementById('lec-video-name').textContent = 'Chọn file video từ máy';
  document.getElementById('lec-video-meta').textContent = 'Có thể bỏ trống và tải video lên sau';
  document.getElementById('lec-upload-progress').classList.add('hidden');
  document.getElementById('lec-upload-pct').textContent = '0%';
  document.getElementById('lec-upload-bar').style.width = '0%';
}

// ── Tuần học & hạn nộp ───────────────────────────────────
let _gvCourses = [];
let _scheduleCourseId = null;

function weekOptions(selected) {
  let html = `<option value="" ${selected ? '' : 'selected'}>Chưa xếp tuần</option>`;
  for (let w = 1; w <= 24; w++) html += `<option value="${w}" ${Number(selected) === w ? 'selected' : ''}>Tuần ${w}</option>`;
  return html;
}
document.getElementById('lec-week').innerHTML = weekOptions(null);

async function setLectureWeek(lectureId, select) {
  try {
    const json = await (await fetch('/api/gv/lectures/' + lectureId + '/week', {
      method: 'PUT', credentials: 'include',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ week_number: select.value || null }),
    })).json();
    if (!json.success) { showToast(json.message || 'Không lưu được tuần', 'error'); return; }
    const lecture = _allLectures.find(l => l.id === lectureId);
    if (lecture) lecture.week_number = select.value ? Number(select.value) : null;
    showToast(select.value ? 'Đã xếp vào tuần ' + select.value : 'Đã bỏ xếp tuần', 'success');
    refreshCourseEditor();
  } catch { showToast('Không thể kết nối server.', 'error'); }
}

function openScheduleModal(courseId) {
  const course = _gvCourses.find(c => c.id === courseId) || (_ceOutline?.course.id === courseId ? _ceOutline.course : null);
  _scheduleCourseId = courseId;
  document.getElementById('schedule-course').textContent = course?.title || '';
  document.getElementById('schedule-weekday').innerHTML = EngProDeadline.WEEKDAYS
    .map((name, i) => i ? `<option value="${i}">${name}</option>` : '').join('');
  document.getElementById('schedule-enabled').checked = !!course?.due_weekday;
  document.getElementById('schedule-weekday').value = course?.due_weekday || 6;
  document.getElementById('schedule-time').value = course?.due_time ? String(course.due_time).slice(0, 5) : '21:00';
  document.getElementById('schedule-err').classList.add('hidden');
  toggleScheduleFields();
  openModal('modal-schedule');
}

function toggleScheduleFields() {
  const on = document.getElementById('schedule-enabled').checked;
  document.getElementById('schedule-fields').classList.toggle('opacity-40', !on);
  ['schedule-weekday', 'schedule-time'].forEach(id => { document.getElementById(id).disabled = !on; });
}

async function saveSchedule() {
  const on = document.getElementById('schedule-enabled').checked;
  const time = document.getElementById('schedule-time').value;
  const errEl = document.getElementById('schedule-err');
  if (on && !time) { errEl.textContent = 'Chọn giờ hạn nộp'; errEl.classList.remove('hidden'); return; }
  const btn = document.getElementById('btn-save-schedule');
  btn.disabled = true;
  try {
    const json = await (await fetch('/api/gv/courses/' + _scheduleCourseId + '/schedule', {
      method: 'PUT', credentials: 'include',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(on
        ? { due_weekday: Number(document.getElementById('schedule-weekday').value), due_time: time }
        : { due_weekday: null, due_time: null }),
    })).json();
    if (!json.success) { errEl.textContent = json.message || 'Không lưu được'; errEl.classList.remove('hidden'); return; }
    closeModal('modal-schedule');
    showToast(on ? 'Đã đặt hạn nộp hằng tuần' : 'Đã bỏ hạn nộp', 'success');
    loadGVCourses();
    refreshCourseEditor();
  } catch { errEl.textContent = 'Không thể kết nối server.'; errEl.classList.remove('hidden'); }
  finally { btn.disabled = false; }
}

async function deleteGVLecture(id) {
  if (!confirm('Xóa bài giảng này? Video của bài giảng cũng sẽ bị xóa.')) return;
  try {
    const json = await (await fetch('/api/gv/lectures/' + id, { method: 'DELETE', credentials: 'include' })).json();
    if (!json.success) { showToast(json.message || 'Không xóa được bài giảng', 'error'); return; }
    showToast('Đã xóa bài giảng', 'success');
    loadGVLectures();
    refreshCourseEditor();
  } catch { showToast('Không thể kết nối server.', 'error'); }
}

// ── Video bài giảng (kiểm tra & upload file dùng js/media.js) ──
let _pickedLectureVideo = null;  // { file, duration, error } — file chọn trong modal thêm bài giảng
let _tableVideoLectureId = null; // bài giảng đang chọn video từ bảng
const uploadLectureVideo = (lectureId, file, duration, onProgress) =>
  EngProMedia.upload('/api/gv/lectures/' + lectureId + '/video', 'video', file, duration, onProgress);

async function onLectureVideoPicked(input) {
  const file = input.files[0];
  const nameEl = document.getElementById('lec-video-name');
  const metaEl = document.getElementById('lec-video-meta');
  if (!file) return;
  nameEl.textContent = file.name;
  metaEl.textContent = 'Đang kiểm tra video...';
  _pickedLectureVideo = await EngProMedia.inspect(file, 'video');
  if (_pickedLectureVideo.error) {
    metaEl.innerHTML = `<span class="text-error">${_pickedLectureVideo.error}</span>`;
    return;
  }
  metaEl.textContent = `${EngProMedia.fmtDuration(_pickedLectureVideo.duration)} · ${EngProMedia.fmtSize(file.size)}`;
  // Tự điền thời lượng (phút) theo video
  document.getElementById('lec-duration').value = Math.ceil(_pickedLectureVideo.duration / 60);
}

function pickVideoForLecture(lectureId) {
  _tableVideoLectureId = lectureId;
  const input = document.getElementById('table-video-file');
  input.value = '';
  input.click();
}

async function onTableVideoPicked(input) {
  const file = input.files[0];
  const lecture = _allLectures.find(l => l.id === _tableVideoLectureId) || ceFindLecture(_tableVideoLectureId);
  if (!file || !lecture) return;
  const checked = await EngProMedia.inspect(file, 'video');
  if (checked.error) { showToast(checked.error, 'error'); return; }
  if (lecture.video_path && !confirm('Bài giảng đã có video. Thay bằng video mới?')) return;

  document.getElementById('vu-lecture-title').textContent = lecture.title;
  document.getElementById('vu-file-name').textContent = file.name;
  document.getElementById('vu-file-meta').textContent = `${EngProMedia.fmtDuration(checked.duration)} · ${EngProMedia.fmtSize(file.size)}`;
  document.getElementById('vu-status').textContent = 'Đang tải lên...';
  document.getElementById('vu-status').className = '';
  document.getElementById('vu-pct').textContent = '0%';
  document.getElementById('vu-bar').style.width = '0%';
  document.getElementById('vu-close').classList.add('hidden');
  openModal('modal-video-upload');

  try {
    await uploadLectureVideo(lecture.id, file, checked.duration, pct => {
      document.getElementById('vu-pct').textContent = pct + '%';
      document.getElementById('vu-bar').style.width = pct + '%';
      if (pct === 100) document.getElementById('vu-status').textContent = 'Đang lưu trên máy chủ...';
    });
    closeModal('modal-video-upload');
    showToast('Đã tải video lên!', 'success');
    loadGVLectures();
    refreshCourseEditor();
  } catch (e) {
    document.getElementById('vu-status').textContent = e.message;
    document.getElementById('vu-status').className = 'text-error';
    document.getElementById('vu-close').classList.remove('hidden');
  }
}

async function deleteLectureVideo(lectureId) {
  if (!confirm('Gỡ video khỏi bài giảng này? File video sẽ bị xóa khỏi máy chủ.')) return;
  try {
    const json = await (await fetch('/api/gv/lectures/' + lectureId + '/video', { method: 'DELETE', credentials: 'include' })).json();
    if (!json.success) { showToast(json.message || 'Không gỡ được video', 'error'); return; }
    showToast('Đã gỡ video', 'success');
    loadGVLectures();
    refreshCourseEditor();
  } catch { showToast('Không thể kết nối server.', 'error'); }
}

function previewLectureVideo(lectureId) {
  const lecture = _allLectures.find(l => l.id === lectureId) || ceFindLecture(lectureId);
  document.getElementById('vp-title').textContent = lecture?.title || '';
  document.getElementById('vp-video').src = '/api/lectures/' + lectureId + '/video';
  openModal('modal-video-preview');
}

function closeVideoPreview() {
  const video = document.getElementById('vp-video');
  video.pause();
  video.removeAttribute('src');
  video.load();
  closeModal('modal-video-preview');
}
