const courseId = document.getElementById('detail').dataset.courseId;
const byId = id => document.getElementById(id);

function toast(message, ok = true) {
  const el = byId('toast');
  el.textContent = message;
  el.className = `fixed bottom-6 left-1/2 -translate-x-1/2 z-[70] px-5 py-3 rounded-xl shadow-lg text-sm font-semibold text-white ${ok ? 'bg-green-600' : 'bg-red-600'}`;
  clearTimeout(toast._t);
  toast._t = setTimeout(() => el.classList.add('hidden'), 3500);
}

async function api(url, method, body) {
  const res = await fetch(url, {
    method, credentials: 'include', headers: { 'Content-Type': 'application/json' }, body: body && JSON.stringify(body),
  });
  const json = await res.json().catch(() => ({ success: false, message: 'Không thể kết nối server' }));
  if (!json.success) throw new Error(json.message || 'Có lỗi xảy ra');
  return json.data;
}

// ── Lộ trình ──
byId('toggle-weeks').addEventListener('click', e => {
  const weeks = [...document.querySelectorAll('#curriculum details')];
  const open = weeks.some(d => !d.open);
  weeks.forEach(d => { d.open = open; });
  e.target.textContent = open ? 'Thu gọn tất cả' : 'Mở rộng tất cả';
});

// ── Đánh giá: bộ lọc sao và số đánh giá đang hiện nằm ở địa chỉ gửi lên máy chủ ──
const PAGE_SIZE = 8;
let starFilter = 0;
let shownReviews = PAGE_SIZE;
function refreshReviews(extra = []) {
  const url = new URL(location.href);
  url.hash = '';
  url.searchParams.set('shown', shownReviews);
  if (starFilter) url.searchParams.set('rating', starFilter);
  else url.searchParams.delete('rating');
  return refreshParts(['rating-summary', 'review-results', ...extra], url).catch(e => toast(e.message, false));
}
async function refreshAfterReview() {
  await refreshReviews(['my-review-area', 'hero-rating', 'teacher-stats']);
  setRating(Number(byId('my-review')?.dataset.rating || 0));
}

const STAR_LABELS = ['', 'Rất tệ', 'Chưa tốt', 'Bình thường', 'Tốt', 'Tuyệt vời'];
let myRating = 0;
function setRating(value) {
  myRating = value;
  const picker = byId('star-picker');
  if (!picker) return;   // người xem không được đánh giá
  picker.innerHTML = [1, 2, 3, 4, 5].map(i => `
    <button type="button" role="radio" aria-checked="${i === value}" aria-label="${i} sao: ${STAR_LABELS[i]}" data-star="${i}"
      class="p-0.5 rounded hover:scale-110 transition-transform ${i <= value ? 'text-amber-500' : 'text-outline-variant'}">
      <span class="material-symbols-outlined text-3xl"${i <= value ? ' style="font-variation-settings:\'FILL\' 1"' : ''} aria-hidden="true">star</span>
    </button>`).join('');
  byId('star-label').textContent = value ? STAR_LABELS[value] : 'Chọn số sao';
}

async function submitReview() {
  const errorEl = byId('review-error');
  const btn = byId('review-submit');
  errorEl.classList.add('hidden');
  if (!myRating) { errorEl.textContent = 'Chọn số sao trước khi gửi.'; errorEl.classList.remove('hidden'); return; }
  btn.disabled = true;
  try {
    const saved = await api(`/api/user/courses/${courseId}/review`, 'PUT', { rating: myRating, comment: byId('review-comment').value });
    toast(saved.created ? 'Cảm ơn bạn đã đánh giá khóa học!' : 'Đã cập nhật đánh giá.');
    await refreshAfterReview();
  } catch (e) {
    errorEl.textContent = e.message;
    errorEl.classList.remove('hidden');
  } finally { btn.disabled = false; }
}

// Gắn vào document vì các khối bên dưới được thay mới sau mỗi lần nạp lại
document.addEventListener('submit', e => {
  if (e.target.id !== 'my-review') return;
  e.preventDefault();
  submitReview();
});

document.addEventListener('click', async e => {
  const hit = selector => e.target.closest(selector);
  let el;
  if ((el = hit('[data-enroll]'))) {
    EngProEnroll.open(JSON.parse(el.dataset.enroll), {
      onDone: () => {
        toast('Đã gửi đăng ký. Trung tâm sẽ kích hoạt khóa học cho bạn sớm.');
        refreshParts(['enroll-card', 'my-review-area']).catch(err => toast(err.message, false));
      },
    });
  } else if ((el = hit('[data-star]'))) {
    setRating(Number(el.dataset.star));
  } else if ((el = hit('[data-filter-star]'))) {
    const star = Number(el.dataset.filterStar);
    starFilter = starFilter === star ? 0 : star;   // bấm lại mức đang lọc thì bỏ lọc
    shownReviews = PAGE_SIZE;
    refreshReviews();
  } else if (hit('#review-more')) {
    shownReviews += PAGE_SIZE;
    refreshReviews();
  } else if (hit('#review-delete')) {
    if (!confirm('Xóa đánh giá của bạn về khóa học này?')) return;
    try {
      await api(`/api/user/courses/${courseId}/review`, 'DELETE');
      toast('Đã xóa đánh giá.');
      await refreshAfterReview();
    } catch (err) { toast(err.message, false); }
  } else if (hit('[data-review]')) {
    reviewAction(hit('[data-review]'), hit);
  }
});

// Giảng viên phản hồi, admin ẩn/hiện đánh giá
async function reviewAction(article, hit) {
  const form = article.querySelector('[data-reply-form]');
  try {
    if (hit('[data-reply]')) {
      form.classList.remove('hidden');
      form.querySelector('textarea').focus();
    } else if (hit('[data-reply-cancel]')) {
      form.classList.add('hidden');
    } else if (hit('[data-reply-save]')) {
      await api(`/api/gv/reviews/${article.dataset.review}/reply`, 'PUT', { reply: form.querySelector('textarea').value });
      toast('Đã lưu phản hồi.');
      await refreshReviews();
    } else if (hit('[data-moderate]')) {
      const hide = hit('[data-moderate]').dataset.moderate === 'hide';
      await api(`/api/admin/reviews/${article.dataset.review}`, 'PUT', { hidden: hide });
      toast(hide ? 'Đã ẩn đánh giá.' : 'Đã hiện lại đánh giá.');
      await refreshAfterReview();
    }
  } catch (err) { toast(err.message, false); }
}

setRating(Number(byId('my-review')?.dataset.rating || 0));
