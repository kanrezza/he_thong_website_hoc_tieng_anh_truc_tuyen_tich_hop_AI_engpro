document.getElementById('payments').addEventListener('click', e => {
  const btn = e.target.closest('button');
  if (!btn) return;
  if (btn.dataset.copy) copyText(btn.dataset.copy, btn);
  else if (btn.dataset.transfer) toggleTransfer(btn);
  else if (btn.dataset.vnpay) payWithVnpay(Number(btn.dataset.vnpay), btn);
});

function copyText(text, btn) {
  navigator.clipboard.writeText(text).then(() => {
    const orig = btn.textContent;
    btn.textContent = 'Đã sao chép';
    setTimeout(() => { btn.textContent = orig; }, 1500);
  });
}

// Khoản chờ xác nhận: mở/đóng mã QR và thông tin chuyển khoản
function toggleTransfer(btn) {
  const open = !document.getElementById(btn.dataset.transfer).classList.toggle('hidden');
  btn.querySelector('[data-label]').textContent = open ? 'Ẩn thông tin chuyển khoản' : 'Xem thông tin chuyển khoản';
  btn.querySelector('[data-icon]').textContent = open ? 'expand_less' : 'expand_more';
}

async function payWithVnpay(courseId, btn) {
  btn.disabled = true;
  try {
    const json = await (await fetch('/api/payments/vnpay/create', {
      method: 'POST', credentials: 'include',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ course_id: courseId }),
    })).json();
    if (!json.success) throw new Error(json.message);
    window.location.href = json.data.payment_url;
  } catch (e) {
    alert(e.message || 'Không tạo được giao dịch VNPay');
    btn.disabled = false;
  }
}
