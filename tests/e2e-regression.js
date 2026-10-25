// Kiểm thử hồi quy cho hai lỗi đã sửa:
// 1. Lượt tra cứu web khi chấm bài viết không được trừ vào hạn mức chấm bài của học viên (mặc định 5 bài/ngày)
// 2. Đổi mật khẩu trong Cài đặt tài khoản phải băm bcrypt hệ số 12 như các chỗ khác
// Chạy với AI giả lập: AI_PROVIDER=mock tests/run-suite.sh e2e-regression.js (máy chủ phải chạy với AI_PROVIDER=mock)
const fs = require('fs');
const { execSync } = require('child_process');
const BASE = 'http://127.0.0.1:8099';
let pass = 0, fail = 0;
const check = (n, c, x) => { if (c) { pass++; console.log('  ✓', n); } else { fail++; console.log('  ✗', n, x !== undefined ? JSON.stringify(x).slice(0, 400) : ''); } };
function client() { let cookie = ''; return async (method, url, body) => { const o = { method, headers: {} }; if (cookie) o.headers.cookie = cookie; if (body !== undefined) { o.body = JSON.stringify(body); o.headers['content-type'] = 'application/json'; } const r = await fetch(BASE + url, o); const sc = r.headers.get('set-cookie'); if (sc) cookie = sc.split(';')[0]; return { status: r.status, data: await r.json() }; }; }
const sql = q => execSync(`docker exec engpro-pg-test psql -U postgres -d engpro -tAc "${q.replace(/"/g, '\\"')}"`).toString().trim();
const mails = to => fs.readFileSync(__dirname + '/server.log', 'utf8').split('📧').filter(b => b.includes(`Tới: ${to}\n`));
const lastCode = to => (mails(to).pop() || '').match(/(\d{6}) là mã xác nhận đổi mật khẩu/)?.[1];
const sleep = ms => new Promise(r => setTimeout(r, ms));
const login = async (email, password = '123456') => { const c = client(); const r = await c('POST', '/api/auth/login', { email, password }); return r.data.success ? c : null; };

async function register(name) {
  const email = `${name}.${Date.now()}@example.com`;
  const form = new FormData();
  form.append('name', 'Học viên hồi quy'); form.append('email', email); form.append('password', 'matkhau123'); form.append('role', 'user');
  await fetch(BASE + '/api/auth/register', { method: 'POST', body: form });
  return { email, c: await login(email, 'matkhau123') };
}

async function waitGraded(c, id) {
  for (let i = 0; i < 40; i++) {
    const r = await c('GET', `/api/user/writing/${id}`);
    if (r.data.data && r.data.data.status !== 'grading') return r.data.data.status;
    await sleep(250);
  }
  return 'timeout';
}

(async () => {
  const admin = await login('admin@gmail.com');

  console.log('\n[1. Lượt tra cứu web không trừ vào hạn mức chấm bài viết]');
  const p = await admin('POST', '/api/admin/writing-prompts', {
    task_type: 'ielts_task2', title: 'Remote work',
    prompt_text: 'Some people believe that working from home is better than working in an office. To what extent do you agree or disagree?',
  });
  const P = p.data.data.id;
  const { c: hv } = await register('hoiquy');
  const essay = i => `Essay number ${i}. Working from home gives people more time with their families and saves the time they spend on travelling every day. `
    + 'However, some workers feel lonely and find it hard to focus without colleagues around them. In my opinion, a mix of both is the best choice for most companies today.';
  const statuses = [];
  for (let i = 1; i <= 5; i++) {
    const r = await hv('POST', `/api/writing/prompts/${P}/submit`, { essay: essay(i) });
    statuses.push(r.status === 201 ? await waitGraded(hv, r.data.data.id) : `http ${r.status}`);
  }
  check('nộp đủ 5 bài trong ngày, cả 5 bài đều được chấm', statuses.every(s => s === 'graded'), statuses);
  const uid = sql(`SELECT id FROM users WHERE name='Học viên hồi quy' ORDER BY id DESC LIMIT 1`);
  const graded = Number(sql(`SELECT COUNT(*) FROM ai_usage WHERE user_id=${uid} AND feature='writing' AND status='ok' AND guard IS NULL`));
  const web = Number(sql(`SELECT COUNT(*) FROM ai_usage WHERE user_id=${uid} AND feature='writing' AND status='ok' AND guard='web_check'`));
  check('nhật ký ghi 5 lượt chấm và 5 lượt tra cứu web tách riêng', graded === 5 && web === 5, { graded, web });
  const st = (await hv('GET', '/api/ai/status')).data.data;
  check('trang trạng thái AI báo còn 0 lượt chấm bài', st.remaining.writing === 0, st.remaining);
  const sixth = await hv('POST', `/api/writing/prompts/${P}/submit`, { essay: essay(6) });
  check('bài thứ 6 trong ngày bị từ chối (429)', sixth.status === 429, sixth.data);
  const usage = (await admin('GET', '/api/admin/ai-usage')).data.data;
  const writingRow = usage.features.find(f => f.feature === 'writing');
  check('thống kê của admin không đếm lượt tra cứu web là lượt bị chặn',
    !!writingRow && Number(writingRow.guarded) === 0, writingRow);

  console.log('\n[2. Đổi mật khẩu băm bcrypt hệ số 12]');
  const { email, c: hv2 } = await register('doimk');
  await hv2('POST', '/api/user/password/send-code');
  await sleep(300);
  const code = lastCode(email);
  const r = await hv2('PUT', '/api/user/password', { current_password: 'matkhau123', new_password: 'matkhaumoi456', code });
  check('đổi mật khẩu thành công', r.status === 200, r.data);
  const hash = sql(`SELECT password FROM users WHERE email='${email}'`);
  check('bản băm mới dùng hệ số chi phí 12 ($2b$12$)', hash.startsWith('$2b$12$'), hash.slice(0, 7));
  check('đăng nhập được bằng mật khẩu mới', !!(await login(email, 'matkhaumoi456')));

  console.log(`\nKết quả: ${pass} đạt, ${fail} lỗi`);
})();
