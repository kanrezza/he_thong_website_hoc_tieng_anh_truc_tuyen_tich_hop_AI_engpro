async function submitReject() {
  const reasonEl = document.getElementById('reject-reason');
  const reason = reasonEl.value.trim();
  document.getElementById('reject-error').classList.toggle('hidden', !!reason);
  if (!reason) { reasonEl.focus(); return; }
  const id = window._rejectCourseId;
  if (!id) { closeModal('modal-reject'); return; }
  try {
    const res  = await fetch(`/api/admin/courses/${id}`, {
      method: 'PUT', credentials: 'include',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ action: 'reject', reason }),
    });
    const json = await res.json();
    if (!json.success) return showToast('Lỗi: ' + json.message, 'error');
    closeModal('modal-reject');
    closeCourseReview();
    showToast('Đã gửi yêu cầu chỉnh sửa cho giảng viên.', 'success');
    afterCourseStatusChange();
  } catch { showToast('Không thể kết nối server', 'error'); }
}

// ─── DUYỆT KHÓA HỌC ────────────────────────────────────────
const COURSE_STATUS = {
  draft:    ['Bản nháp', 'bg-gray-100 text-gray-700'],
  pending:  ['Chờ duyệt', 'bg-amber-100 text-amber-700'],
  active:   ['Đang hoạt động', 'bg-green-100 text-green-700'],
  rejected: ['Cần chỉnh sửa', 'bg-red-100 text-error'],
  locked:   ['Tạm khóa', 'bg-gray-200 text-gray-700'],
};
const courseBadge = st => `<span class="px-2 py-0.5 ${(COURSE_STATUS[st] || ['', 'bg-gray-100 text-gray-600'])[1]} rounded-full text-xs font-semibold whitespace-nowrap">${esc((COURSE_STATUS[st] || [st])[0])}</span>`;
const fmtDate = d => (d ? new Date(d).toLocaleDateString('vi-VN') : '—');
const fmtSeconds = sec => {
  const m = Math.round((sec || 0) / 60);
  return m >= 60 ? `${Math.floor(m / 60)} giờ ${m % 60} phút` : `${m} phút`;
};

function afterCourseStatusChange() {
  loadApprove();
  if (document.getElementById('section-courses').classList.contains('active')) loadCourses();
}

async function loadApprove() {
  try {
    const res  = await fetch('/api/admin/courses?status=pending&limit=100', { credentials: 'include' });
    const json = await res.json();
    if (!json.success) return;
    const list    = json.data.rows;
    const container = document.getElementById('approve-list');
    document.getElementById('approve-count').textContent = list.length + ' khóa chờ duyệt';
    setNavBadge('approve-badge', json.data.total ?? list.length);
    if (!list.length) {
      container.innerHTML = `
        <div class="bg-white rounded-2xl border border-outline-variant/40 p-12 flex flex-col items-center justify-center text-center">
          <span class="material-symbols-outlined text-5xl text-outline-variant mb-4">verified</span>
          <h3 class="font-bold text-primary text-base mb-1">Không có khóa học chờ duyệt</h3>
          <p class="text-sm text-on-surface-variant">Khi giảng viên gửi khóa học đã soạn xong, chúng sẽ xuất hiện tại đây.</p>
        </div>`;
      return;
    }
    container.innerHTML = list.map(c => `
      <div class="bg-white rounded-2xl border border-outline-variant/40 p-5">
        <div class="flex flex-wrap items-start justify-between gap-4">
          <div class="flex-grow min-w-0">
            <div class="flex flex-wrap items-center gap-2 mb-1">
              ${courseBadge('pending')}
              <span class="text-xs text-on-surface-variant">Gửi ngày ${fmtDate(c.submitted_at || c.created_at)}</span>
              ${c.reject_reason ? '<span class="px-2 py-0.5 bg-blue-50 text-secondary rounded-full text-xs font-semibold">Gửi lại sau khi sửa</span>' : ''}
            </div>
            <h3 class="font-bold text-primary text-sm mb-0.5 break-words">${esc(c.title)}</h3>
            <p class="text-xs text-on-surface-variant">
              Giảng viên: <span class="font-medium text-on-surface">${esc(c.teacher_name || '—')}</span>
              · ${esc(c.category_name || 'Chưa chọn danh mục')} · ${Number(c.price) ? Number(c.price).toLocaleString('vi-VN') + 'đ' : 'Miễn phí'}
            </p>
            <p class="text-xs text-on-surface-variant mt-1">${c.lecture_count} bài giảng · ${c.material_count} tài liệu · ${c.test_count} bài kiểm tra</p>
            ${c.reject_reason ? `<p class="text-xs text-on-surface-variant mt-2 bg-surface-low rounded-lg px-3 py-2 line-clamp-2"><strong>Lần trước yêu cầu sửa:</strong> ${esc(c.reject_reason)}</p>` : ''}
          </div>
          <div class="flex flex-wrap gap-2 shrink-0">
            <button onclick="openCourseReview(${c.id})"
              class="flex items-center gap-1 px-3 py-2 bg-secondary text-white text-xs font-semibold rounded-xl hover:opacity-90">
              <span class="material-symbols-outlined text-sm">visibility</span>Xem nội dung
            </button>
            <button onclick="adminApproveCourse(${c.id})"
              class="flex items-center gap-1 px-3 py-2 bg-green-600 text-white text-xs font-semibold rounded-xl hover:opacity-90 transition-opacity">
              <span class="material-symbols-outlined text-sm">check_circle</span>Duyệt
            </button>
            <button onclick="adminRejectCourse(${c.id}, this.dataset.title)" data-title="${esc(c.title)}"
              class="flex items-center gap-1 px-3 py-2 border border-error text-error text-xs font-semibold rounded-xl hover:bg-red-50 transition-colors">
              <span class="material-symbols-outlined text-sm">edit_note</span>Yêu cầu sửa
            </button>
          </div>
        </div>
      </div>`).join('');
  } catch (e) { showToast('Không thể tải danh sách duyệt', 'error'); }
}

async function adminCourseAction(id, action, message) {
  try {
    const res  = await fetch(`/api/admin/courses/${id}`, {
      method: 'PUT', credentials: 'include',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ action }),
    });
    const json = await res.json();
    if (!json.success) return showToast('Lỗi: ' + json.message, 'error');
    showToast(message, 'success');
    closeCourseReview();
    afterCourseStatusChange();
  } catch { showToast('Không thể kết nối server', 'error'); }
}
function adminApproveCourse(id) {
  if (!confirm('Duyệt khóa học này? Khóa học sẽ hiển thị ngay cho học viên.')) return;
  adminCourseAction(id, 'approve', 'Đã duyệt khóa học, giảng viên đã được thông báo.');
}
function adminLockCourse(id, lock) {
  if (lock && !confirm('Tạm khóa khóa học? Học viên mới sẽ không thấy khóa học cho tới khi mở lại.')) return;
  adminCourseAction(id, lock ? 'lock' : 'unlock', lock ? 'Đã tạm khóa khóa học.' : 'Đã mở lại khóa học.');
}

function adminRejectCourse(id, title) {
  document.getElementById('reject-course-name').textContent = title;
  document.getElementById('reject-reason').value = '';
  document.getElementById('reject-error').classList.add('hidden');
  window._rejectCourseId = id;
  openModal('modal-reject');
  document.getElementById('reject-reason').focus();
}

// ── Hộp xem nội dung: thông tin, giảng viên, điều kiện, bài giảng theo tuần (video, tài liệu, câu hỏi) ──
let _review = null;
const REVIEW_SKILL = { Listening: 'Nghe', Reading: 'Đọc', Writing: 'Viết', Speaking: 'Nói', Grammar: 'Ngữ pháp', Vocabulary: 'Từ vựng' };

async function openCourseReview(id) {
  const body = document.getElementById('cr-body');
  document.getElementById('cr-title').textContent = 'Đang tải...';
  document.getElementById('cr-status').innerHTML = '';
  document.getElementById('cr-actions').innerHTML = '';
  body.innerHTML = '<p class="py-16 text-center text-sm text-on-surface-variant">Đang tải nội dung khóa học...</p>';
  document.getElementById('modal-course-review').classList.remove('hidden');
  try {
    const json = await (await fetch(`/api/admin/courses/${id}/outline`, { credentials: 'include' })).json();
    if (!json.success) throw new Error(json.message);
    _review = json.data;
    renderCourseReview();
  } catch (e) {
    body.innerHTML = `<p class="py-16 text-center text-sm text-error">${esc(e.message || 'Không tải được khóa học')}</p>`;
  }
}

function closeCourseReview() {
  const modal = document.getElementById('modal-course-review');
  modal.querySelectorAll('video, audio').forEach(media => { media.pause(); media.removeAttribute('src'); media.load(); });
  modal.classList.add('hidden');
  if (/^#approve-\d+$/.test(location.hash)) history.replaceState(null, '', location.pathname + location.search);
}

function renderCourseReview() {
  const { course, teacher, lectures, unattached, stats, checklist } = _review;
  document.getElementById('cr-title').textContent = course.title;
  document.getElementById('cr-status').innerHTML = courseBadge(course.status);
  const section = (title, html) => `<section class="mb-6"><h4 class="text-sm font-bold text-primary mb-2">${title}</h4>${html}</section>`;

  const info = `
    <div class="grid md:grid-cols-2 gap-4">
      <div class="bg-surface-low rounded-xl p-4 text-sm space-y-1.5">
        <p><span class="text-on-surface-variant">Danh mục:</span> ${esc(course.category_name || 'Chưa chọn')}</p>
        <p><span class="text-on-surface-variant">Trình độ:</span> ${esc(course.level)}${course.band_from || course.band_to ? ` · band ${esc(course.band_from || '?')} → ${esc(course.band_to || '?')}` : ''}</p>
        <p><span class="text-on-surface-variant">Học phí:</span> <strong>${Number(course.price) ? Number(course.price).toLocaleString('vi-VN') + 'đ' : 'Miễn phí'}</strong></p>
        <p><span class="text-on-surface-variant">Hạn nộp:</span> ${course.due_weekday ? ['', 'Thứ 2', 'Thứ 3', 'Thứ 4', 'Thứ 5', 'Thứ 6', 'Thứ 7', 'Chủ nhật'][course.due_weekday] + ' lúc ' + String(course.due_time).slice(0, 5) + ' hằng tuần' : 'Không đặt'}</p>
        <p><span class="text-on-surface-variant">Nội dung:</span> ${stats.lectures} bài giảng, ${stats.videos} video (${fmtSeconds(stats.video_seconds)}), ${stats.materials} tài liệu, ${stats.tests} bài kiểm tra, ${stats.questions} câu hỏi</p>
      </div>
      <div class="bg-surface-low rounded-xl p-4 text-sm">
        ${teacher ? `
          <p class="font-semibold text-on-surface">${esc(teacher.name)}</p>
          <p class="text-xs text-on-surface-variant">${esc(teacher.email)}${teacher.specialty ? ' · ' + esc(teacher.specialty) : ''} · ${teacher.active_courses} khóa đang hoạt động</p>
          ${teacher.bio ? `<p class="text-xs text-on-surface mt-2 whitespace-pre-line line-clamp-4">${esc(teacher.bio)}</p>` : '<p class="text-xs text-on-surface-variant mt-2 italic">Giảng viên chưa viết phần giới thiệu.</p>'}
          ${teacher.cv_url ? `<button onclick="viewCV(this.dataset.cv, this.dataset.name, ${teacher.id})" data-cv="${esc(teacher.cv_url)}" data-name="${esc(teacher.name)}" class="mt-2 text-xs font-semibold text-secondary hover:underline">Xem CV giảng viên</button>` : ''}` : '<p class="text-on-surface-variant">Không có thông tin giảng viên.</p>'}
      </div>
    </div>
    ${course.description ? `<p class="text-sm text-on-surface whitespace-pre-line mt-4">${esc(course.description)}</p>` : '<p class="text-sm text-error mt-4">Chưa có mô tả.</p>'}
    ${course.objectives_list.length ? `<ul class="mt-3 grid md:grid-cols-2 gap-x-6 gap-y-1.5 text-sm">${course.objectives_list.map(o => `<li class="flex gap-2"><span class="material-symbols-outlined text-green-600 text-base">check</span>${esc(o)}</li>`).join('')}</ul>` : ''}
    ${course.reject_reason ? `<p class="mt-4 text-xs bg-red-50 text-red-900 rounded-xl px-3 py-2"><strong>Yêu cầu sửa lần trước:</strong> ${esc(course.reject_reason)}</p>` : ''}`;

  const checks = `<ul class="grid md:grid-cols-2 gap-2">${checklist.items.map(i => `
    <li class="flex items-start gap-2 text-sm">
      <span class="material-symbols-outlined text-lg ${i.ok ? 'text-green-600' : i.required === false ? 'text-amber-500' : 'text-error'}">${i.ok ? 'check_circle' : i.required === false ? 'info' : 'cancel'}</span>
      <span>${esc(i.label)}${i.hint ? `<span class="block text-xs text-on-surface-variant">${esc(i.hint)}</span>` : ''}</span>
    </li>`).join('')}</ul>`;

  const groups = new Map();
  lectures.forEach(l => { const k = l.week_number || 0; if (!groups.has(k)) groups.set(k, []); groups.get(k).push(l); });
  const keys = [...groups.keys()].sort((a, b) => (a || 999) - (b || 999));
  const curriculum = lectures.length ? keys.map(week => `
    <div class="mb-4">
      <p class="text-xs font-bold uppercase tracking-wider text-on-surface-variant mb-2">${week ? 'Tuần ' + week : 'Chưa xếp tuần'}</p>
      <div class="space-y-3">${groups.get(week).map(reviewLectureHtml).join('')}</div>
    </div>`).join('') : '<p class="text-sm text-error">Khóa học chưa có bài giảng.</p>';
  const loose = unattached.materials.length || unattached.tests.length
    ? `<p class="text-xs text-amber-800 bg-amber-50 rounded-lg px-3 py-2">Có ${unattached.materials.length} tài liệu và ${unattached.tests.length} bài kiểm tra chưa gắn với bài giảng nào.</p>` : '';

  document.getElementById('cr-body').innerHTML =
    section('Thông tin chung', info) + section('Điều kiện nội dung', checks) + section('Bài giảng, tài liệu và bài kiểm tra', curriculum + loose);

  const actions = document.getElementById('cr-actions');
  const btn = 'px-4 py-2 text-sm font-semibold rounded-xl';
  actions.innerHTML = `
    <a href="course-detail.html?id=${course.id}" target="_blank" rel="noopener" class="${btn} border border-outline-variant text-primary hover:bg-white mr-auto">Xem trang khóa học</a>
    ${['pending', 'draft'].includes(course.status) ? `<button onclick="adminRejectCourse(${course.id}, this.dataset.title)" data-title="${esc(course.title)}" class="${btn} border border-error text-error hover:bg-red-50">Yêu cầu sửa</button>` : ''}
    ${course.status === 'pending' ? `<button onclick="adminApproveCourse(${course.id})" class="${btn} bg-green-600 text-white hover:opacity-90">Duyệt khóa học</button>` : ''}
    ${course.status === 'active' ? `<button onclick="adminLockCourse(${course.id}, true)" class="${btn} border border-outline-variant text-on-surface hover:bg-white">Tạm khóa</button>` : ''}
    ${course.status === 'locked' ? `<button onclick="adminLockCourse(${course.id}, false)" class="${btn} bg-primary text-white hover:opacity-90">Mở lại khóa học</button>` : ''}`;
}

function reviewLectureHtml(l) {
  return `
    <div class="border border-outline-variant/40 rounded-xl p-3 md:p-4" data-lecture="${l.id}">
      <div class="flex flex-wrap items-start gap-3">
        <span class="material-symbols-outlined text-2xl ${l.has_video ? 'text-secondary' : 'text-outline'}">${l.has_video ? 'play_circle' : 'article'}</span>
        <div class="flex-1 min-w-[10rem]">
          <p class="font-semibold text-sm text-on-surface break-words">${esc(l.title)}</p>
          <p class="text-xs text-on-surface-variant">${esc(REVIEW_SKILL[l.skill] || l.skill)} · ${l.has_video ? 'Video ' + fmtSeconds(l.video_duration) : 'Không có video'}</p>
          ${l.description ? `<p class="text-xs text-on-surface mt-1 whitespace-pre-line">${esc(l.description)}</p>` : ''}
        </div>
        ${l.has_video ? `<button onclick="toggleReviewVideo(${l.id}, this)" class="text-xs font-semibold text-secondary hover:underline">Xem video</button>` : ''}
      </div>
      <div data-video class="hidden mt-3"></div>
      ${l.materials.length ? `<ul class="mt-3 space-y-1 text-xs">${l.materials.map(m => `
        <li class="flex items-center gap-2"><span class="material-symbols-outlined text-base text-on-surface-variant">attach_file</span>
          <a href="/${esc(m.filepath)}" target="_blank" rel="noopener" class="text-secondary hover:underline truncate">${esc(m.filename)}</a></li>`).join('')}</ul>` : ''}
      ${l.tests.map(t => `
        <div class="mt-3 bg-surface-low rounded-lg px-3 py-2 text-xs">
          <div class="flex flex-wrap items-center gap-x-3 gap-y-1">
            <span class="material-symbols-outlined text-base text-secondary">quiz</span>
            <span class="font-semibold">${esc(t.title)}</span>
            <span class="${t.question_count ? 'text-on-surface-variant' : 'text-error font-semibold'}">${t.question_count} câu · đạt ${t.pass_percent}%</span>
            <button onclick="toggleReviewQuestions(${t.id}, this)" class="ml-auto font-semibold text-secondary hover:underline">Xem câu hỏi</button>
          </div>
          <div data-questions="${t.id}" class="hidden mt-2"></div>
        </div>`).join('')}
    </div>`;
}

function toggleReviewVideo(lectureId, btn) {
  const box = btn.closest('[data-lecture]').querySelector('[data-video]');
  const open = box.classList.toggle('hidden') === false;
  btn.textContent = open ? 'Ẩn video' : 'Xem video';
  if (open && !box.firstChild) {
    box.innerHTML = `<video class="w-full max-h-80 rounded-lg bg-black" controls controlsList="nodownload" preload="metadata" src="/api/lectures/${lectureId}/video"></video>`;
  } else if (!open) {
    box.querySelector('video')?.pause();
  }
}

async function toggleReviewQuestions(testId, btn) {
  const box = document.querySelector(`#cr-body [data-questions="${testId}"]`);
  const open = box.classList.toggle('hidden') === false;
  btn.textContent = open ? 'Ẩn câu hỏi' : 'Xem câu hỏi';
  if (!open || box.dataset.loaded) return;
  box.innerHTML = '<p class="text-on-surface-variant">Đang tải...</p>';
  try {
    const json = await (await fetch(`/api/admin/tests/${testId}/content`, { credentials: 'include' })).json();
    if (!json.success) throw new Error(json.message);
    box.dataset.loaded = '1';
    const { sections, questions } = json.data;
    const TFNG = { TRUE: 'True', FALSE: 'False', NOT_GIVEN: 'Not Given' };
    const questionHtml = (q, i) => `
      <li class="bg-white rounded-lg px-3 py-2">
        <p class="text-on-surface whitespace-pre-line"><strong>${i + 1}.</strong> ${esc(q.question_text)}</p>
        ${q.question_type === 'mcq'
          ? `<p class="mt-1 flex flex-wrap gap-x-4 gap-y-1">${['a', 'b', 'c', 'd'].filter(k => q['option_' + k]).map(k => `<span class="${q.correct_answer === k.toUpperCase() ? 'text-green-700 font-semibold' : 'text-on-surface-variant'}">${k.toUpperCase()}. ${esc(q['option_' + k])}</span>`).join('')}</p>`
          : `<p class="mt-1 text-green-700 font-semibold">Đáp án: ${esc(q.question_type === 'fill' ? (q.accepted_answers || []).join(' / ') : TFNG[q.correct_answer])}</p>`}
      </li>`;
    let index = 0;
    const blocks = sections.map(sec => {
      const items = questions.filter(q => q.section_id === sec.id);
      return `
        <div class="mb-2">
          <p class="font-semibold text-primary">${sec.type === 'listening' ? 'Phần nghe' : 'Phần đọc'}${sec.title ? ': ' + esc(sec.title) : ''}</p>
          ${sec.type === 'listening' && sec.has_audio ? `<audio controls preload="none" class="w-full mt-1" src="/api/sections/${sec.id}/audio"></audio>` : ''}
          ${sec.passage ? `<p class="mt-1 text-on-surface-variant whitespace-pre-line line-clamp-4">${esc(sec.passage)}</p>` : ''}
          <ol class="mt-1 space-y-1">${items.map(q => questionHtml(q, index++)).join('')}</ol>
        </div>`;
    }).join('');
    const loose = questions.filter(q => !q.section_id);
    box.innerHTML = (blocks + (loose.length ? `<ol class="space-y-1">${loose.map(q => questionHtml(q, index++)).join('')}</ol>` : '')) || '<p class="text-error">Chưa có câu hỏi.</p>';
  } catch (e) {
    box.innerHTML = `<p class="text-error">${esc(e.message || 'Không tải được câu hỏi')}</p>`;
  }
}
