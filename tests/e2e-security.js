// Kiểm thử bảo mật và phân quyền: dò mật khẩu, xác thực hai lớp, phiên đăng nhập, phân quyền theo vai trò
// và quyền sở hữu, chèn mã SQL, dữ liệu độc hại, tệp và header, chữ ký thanh toán VNPay.
// Máy chủ cần chạy với VNP_TMN_CODE và VNP_HASH_SECRET thử nghiệm (tiến trình kiểm thử cũng đọc hai biến này).
// Chạy: VNP_TMN_CODE=ENGPROTEST VNP_HASH_SECRET=khoathunghiemengpro2026 tests/run-suite.sh e2e-security.js
const { execSync } = require('child_process');
const path = require('path');
const { TOTP, Secret } = require(path.join(__dirname, '..', 'node_modules', 'otpauth'));
const vnpay = require(path.join(__dirname, '..', 'vnpay'));
const BASE = 'http://127.0.0.1:8099';
let pass = 0, fail = 0;
const check = (n, c, x) => { if (c) { pass++; console.log('  ✓', n); } else { fail++; console.log('  ✗', n, x !== undefined ? JSON.stringify(x).slice(0, 400) : ''); } };
function client() {
  let cookie = '';
  const c = async (method, url, body, isForm = false) => {
    const o = { method, headers: {}, redirect: 'manual' };
    if (cookie) o.headers.cookie = cookie;
    if (body !== undefined) { if (isForm) o.body = body; else { o.body = JSON.stringify(body); o.headers['content-type'] = 'application/json'; } }
    const r = await fetch(BASE + url, o);
    const sc = r.headers.get('set-cookie');
    if (sc) { cookie = sc.split(';')[0]; c.lastSetCookie = sc; }
    const text = await r.text();
    let data; try { data = JSON.parse(text); } catch { data = text; }
    return { status: r.status, data, headers: r.headers };
  };
  return c;
}
// Thoát dấu " và $ để chuỗi băm bcrypt ($2b$12$...) không bị shell hiểu là biến
const sql = q => execSync(`docker exec engpro-pg-test psql -U postgres -d engpro -tAc "${q.replace(/["$`\\]/g, m => '\\' + m)}"`).toString().trim().split('\n')[0];
const login = async (email, password = '123456') => { const c = client(); const r = await c('POST', '/api/auth/login', { email, password }); return r.data.success ? c : null; };
const SEED_HASH = sql(`SELECT password FROM users WHERE email='admin@gmail.com'`); // bản băm của mật khẩu 123456
let seq = 0;
function newUser(role, name) {
  const email = `${role}.${Date.now()}.${++seq}@example.com`;
  const id = sql(`INSERT INTO users (name, email, password, role, specialty, status) VALUES ('${name}', '${email}', '${SEED_HASH}', '${role}', ${role === 'gv' ? "'IELTS'" : 'NULL'}, 'active') RETURNING id`).split('\n')[0];
  return { id: Number(id), email };
}
const vnpQuery = params => {
  const data = vnpay.signData(params);
  return `${data}&vnp_SecureHash=${vnpay.hmac(data)}`;
};

(async () => {
  const admin = await login('admin@gmail.com');
  const gv1 = await login('hoang@gmail.com');

  console.log('\n[1. Chống dò mật khẩu]');
  const victim = newUser('user', 'Nạn nhân dò mật khẩu');
  const bad = [];
  for (let i = 0; i < 5; i++) bad.push((await client()('POST', '/api/auth/login', { email: victim.email, password: 'sai' + i })).status);
  const locked = await client()('POST', '/api/auth/login', { email: victim.email, password: '123456' });
  check('5 lần sai mật khẩu đều trả 401', bad.every(s => s === 401), bad);
  check('lần thứ 6 bị chặn tạm thời (429) kể cả khi nhập đúng mật khẩu', locked.status === 429 && /thử lại sau \d+ phút/.test(locked.data.message), locked.data);
  const noUser = await client()('POST', '/api/auth/login', { email: `khongtontai.${Date.now()}@example.com`, password: 'abcdefgh' });
  const wrongPw = await client()('POST', '/api/auth/login', { email: 'hoang@gmail.com', password: 'saimatkhau' });
  check('email không tồn tại và sai mật khẩu trả cùng một thông báo (không lộ tài khoản)', noUser.status === 401 && noUser.data.message === wrongPw.data.message, [noUser.data, wrongPw.data]);

  console.log('\n[2. Xác thực hai lớp]');
  const u2 = newUser('user', 'Học viên hai lớp');
  const s2 = await login(u2.email);
  const setup = await s2('POST', '/api/user/2fa/setup');
  const totp = new TOTP({ secret: Secret.fromBase32(setup.data.data.secret), digits: 6, period: 30 });
  const en = await s2('POST', '/api/user/2fa/enable', { code: totp.generate() });
  const codes = en.data.data?.recovery_codes || [];
  check('bật xác thực hai lớp bằng mã TOTP, nhận 8 mã dự phòng', en.status === 200 && codes.length === 8, en.data);
  const c2 = client();
  const step1 = await c2('POST', '/api/auth/login', { email: u2.email, password: '123456' });
  const meBefore = await c2('GET', '/api/auth/me');
  check('đúng mật khẩu chỉ qua bước 1, chưa có phiên đăng nhập', step1.data.data?.requires_2fa === true && meBefore.status === 401, { step1: step1.data, me: meBefore.status });
  const wrong = await c2('POST', '/api/auth/login/2fa', { code: '000000' });
  check('mã sai → 401 và báo số lần thử còn lại', wrong.status === 401 && /còn \d+ lần/.test(wrong.data.message), wrong.data);
  const ok2 = await c2('POST', '/api/auth/login/2fa', { code: totp.generate() });
  check('mã TOTP đúng → đăng nhập thành công', ok2.status === 200 && (await c2('GET', '/api/auth/me')).status === 200, ok2.data);
  const c3 = client();
  await c3('POST', '/api/auth/login', { email: u2.email, password: '123456' });
  const rec = await c3('POST', '/api/auth/login/2fa', { code: codes[0] });
  const c4 = client();
  await c4('POST', '/api/auth/login', { email: u2.email, password: '123456' });
  const reuse = await c4('POST', '/api/auth/login/2fa', { code: codes[0] });
  check('mã dự phòng dùng được một lần, dùng lại bị từ chối', rec.status === 200 && reuse.status === 401, { first: rec.status, again: reuse.status });

  console.log('\n[3. Phiên đăng nhập]');
  const u3 = newUser('user', 'Học viên phiên');
  const devA = client();
  await devA('POST', '/api/auth/login', { email: u3.email, password: '123456' });
  const cookieHeader = devA.lastSetCookie || '';
  check('cookie phiên có HttpOnly và SameSite=Lax', /HttpOnly/i.test(cookieHeader) && /SameSite=Lax/i.test(cookieHeader), cookieHeader);
  const devB = await login(u3.email);
  await devA('POST', '/api/user/sessions/logout-others');
  check('"Đăng xuất thiết bị khác": thiết bị B mất phiên, thiết bị A vẫn dùng được',
    (await devB('GET', '/api/auth/me')).status === 401 && (await devA('GET', '/api/auth/me')).status === 200);
  const u4 = newUser('user', 'Học viên bị khóa');
  const s4 = await login(u4.email);
  await admin('POST', `/api/admin/users/${u4.id}/toggle`);
  const afterLock = await s4('GET', '/api/auth/me');
  const relogin = await client()('POST', '/api/auth/login', { email: u4.email, password: '123456' });
  check('admin khóa tài khoản → phiên đang mở mất hiệu lực ngay, đăng nhập lại bị 403', afterLock.status === 401 && relogin.status === 403, { me: afterLock.status, login: relogin.status });

  console.log('\n[4. Phân quyền theo vai trò và quyền sở hữu]');
  const anon = client();
  const guarded = ['/api/user/courses', '/api/user/profile', '/api/gv/courses', '/api/admin/users', '/api/notifications', '/api/user/writing'];
  const anonStatus = [];
  for (const u of guarded) anonStatus.push((await anon('GET', u)).status);
  check('khách gọi 6 API cần đăng nhập đều nhận 401', anonStatus.every(s => s === 401), anonStatus);
  const stu = newUser('user', 'Học viên thường');
  const sStu = await login(stu.email);
  const stuStatus = [(await sStu('GET', '/api/gv/courses')).status, (await sStu('GET', '/api/admin/users')).status, (await sStu('GET', '/api/admin/ai-usage')).status];
  check('học viên gọi API giảng viên và quản trị → 403', stuStatus.every(s => s === 403), stuStatus);
  const gvStatus = [(await gv1('GET', '/api/admin/users')).status, (await gv1('PUT', '/api/admin/enrollments/1', { action: 'approve' })).status];
  check('giảng viên gọi API quản trị → 403', gvStatus.every(s => s === 403), gvStatus);
  const courseId = Number(sql(`INSERT INTO courses (category_id, teacher_id, title, description, price, status, published_at) VALUES (1, 2, 'Khóa của giảng viên Hoàng', 'Mô tả đủ dài cho khóa học kiểm thử bảo mật', 500000, 'active', NOW()) RETURNING id`).split('\n')[0]);
  const lectureId = Number(sql(`INSERT INTO lectures (course_id, title, video_path, order_num) VALUES (${courseId}, 'Bài 1', 'khong-ton-tai.mp4', 1) RETURNING id`).split('\n')[0]);
  const gv2 = newUser('gv', 'Giảng viên khác');
  const sGv2 = await login(gv2.email);
  const edit = await sGv2('PUT', `/api/gv/courses/${courseId}`, { title: 'Bị sửa trộm' });
  const title = sql(`SELECT title FROM courses WHERE id=${courseId}`);
  check('giảng viên khác không sửa được khóa học không phải của mình', [403, 404].includes(edit.status) && title === 'Khóa của giảng viên Hoàng', { status: edit.status, title });
  const video = await sStu('GET', `/api/lectures/${lectureId}/video`);
  check('học viên chưa đăng ký không xem được video (403)', video.status === 403, video.status);

  console.log('\n[5. Chèn mã SQL và dữ liệu độc hại]');
  const inj = await client()('POST', '/api/auth/login', { email: "' OR '1'='1' --", password: "' OR '1'='1" });
  check("đăng nhập bằng chuỗi ' OR '1'='1 → 401, không lỗi hệ thống", inj.status === 401, inj.data);
  const injList = await anon('GET', `/api/courses?type=${encodeURIComponent("IELTS' OR '1'='1")}`);
  const normal = await anon('GET', '/api/courses');
  check('tham số lọc chứa mã SQL không làm lộ thêm dữ liệu, không lỗi 500',
    injList.status === 200 && Array.isArray(injList.data.data) && injList.data.data.length <= normal.data.data.length, { status: injList.status });
  const form = new FormData();
  form.append('name', '<script>alert(1)</script>'); form.append('email', `xss.${Date.now()}@example.com`); form.append('password', 'matkhau123'); form.append('role', 'user');
  const xss = await anon('POST', '/api/auth/register', form, true);
  check('họ tên chứa thẻ <script> bị từ chối (400)', xss.status === 400, xss.data);
  const roleForm = new FormData();
  roleForm.append('name', 'Tự nâng quyền'); roleForm.append('email', `role.${Date.now()}@example.com`); roleForm.append('password', 'matkhau123'); roleForm.append('role', 'admin');
  await anon('POST', '/api/auth/register', roleForm, true);
  const gotRole = sql(`SELECT role FROM users WHERE name='Tự nâng quyền' ORDER BY id DESC LIMIT 1`);
  check('tự đăng ký với vai trò admin không được cấp quyền admin', gotRole !== 'admin', gotRole);

  console.log('\n[6. Tệp tin và header bảo mật]');
  const leaks = [];
  for (const p of ['/server.js', '/db/engpro.sql', '/.env', '/package.json', '/pages/../server.js', '/uploads/videos/khong-ton-tai.mp4']) leaks.push((await anon('GET', p)).status);
  check('không tải được mã nguồn, cấu hình, CSDL hay video trực tiếp', leaks.every(s => s === 404 || s === 401), leaks);
  const trav = await admin('GET', '/uploads/materials/..%2F..%2Fserver.js');
  check('đường dẫn kiểu ../ tới tài liệu không đọc được tệp ngoài thư mục', trav.status === 404 && !String(trav.data).includes('require('), trav.status);
  const home = await anon('GET', '/');
  const h = home.headers;
  check('header chống nhúng trang và chống đoán kiểu tệp có mặt',
    h.get('x-frame-options') === 'DENY' && h.get('x-content-type-options') === 'nosniff' && /frame-ancestors 'none'/.test(h.get('content-security-policy') || ''),
    { xfo: h.get('x-frame-options'), csp: h.get('content-security-policy') });
  check('không để lộ công nghệ máy chủ (không có X-Powered-By)', !h.get('x-powered-by'));
  const fake = new FormData();
  fake.append('avatar', new Blob(['day khong phai anh'], { type: 'image/png' }), 'anh.png');
  const av = await sStu('POST', '/api/user/avatar', fake, true);
  check('tệp văn bản đổi đuôi thành .png bị từ chối khi đổi ảnh đại diện', av.status === 400, av.data);

  console.log('\n[7. Chữ ký và tính toàn vẹn của thanh toán VNPay]');
  const buyer = newUser('user', 'Học viên thanh toán');
  const sBuy = await login(buyer.email);
  const created = await sBuy('POST', '/api/payments/vnpay/create', { course_id: courseId });
  const url = new URL(created.data.data?.payment_url || 'http://x');
  const txnRef = created.data.data?.txn_ref;
  check('tạo giao dịch: đường dẫn có chữ ký, số tiền nhân 100', created.status === 201 && url.searchParams.get('vnp_Amount') === '50000000' && url.searchParams.get('vnp_SecureHash')?.length === 128, created.data);
  const base = { vnp_TmnCode: process.env.VNP_TMN_CODE, vnp_TxnRef: txnRef, vnp_Amount: '50000000', vnp_ResponseCode: '00', vnp_TransactionStatus: '00', vnp_TransactionNo: '14000001', vnp_BankCode: 'NCB', vnp_PayDate: '20260923103000' };
  const forged = await anon('GET', `/api/payments/vnpay/ipn?${vnpay.signData(base)}&vnp_SecureHash=${'a'.repeat(128)}`);
  check('IPN có chữ ký giả → mã 97, giao dịch vẫn chờ', forged.data.RspCode === '97' && sql(`SELECT status FROM payments WHERE txn_ref='${txnRef}'`) === 'pending', forged.data);
  const cheap = await anon('GET', `/api/payments/vnpay/ipn?${vnpQuery({ ...base, vnp_Amount: '100' })}`);
  check('IPN đúng chữ ký nhưng sai số tiền → mã 04, không kích hoạt', cheap.data.RspCode === '04' && sql(`SELECT status FROM payments WHERE txn_ref='${txnRef}'`) === 'pending', cheap.data);
  const good = await anon('GET', `/api/payments/vnpay/ipn?${vnpQuery(base)}`);
  const enrollStatus = sql(`SELECT status FROM enrollments WHERE user_id=${buyer.id} AND course_id=${courseId}`);
  check('IPN hợp lệ → mã 00, giao dịch paid, đăng ký được kích hoạt', good.data.RspCode === '00' && sql(`SELECT status FROM payments WHERE txn_ref='${txnRef}'`) === 'paid' && enrollStatus === 'active', { good: good.data, enrollStatus });
  const replay = await anon('GET', `/api/payments/vnpay/ipn?${vnpQuery(base)}`);
  const back = await anon('GET', `/api/payments/vnpay/return?${vnpQuery(base)}`);
  const notifCount = Number(sql(`SELECT COUNT(*) FROM notifications WHERE user_id=${buyer.id} AND type='enroll_active'`));
  check('gửi lại IPN và Return URL → mã 02, không ghi nhận hai lần, chỉ một thông báo', replay.data.RspCode === '02' && back.status === 302 && notifCount === 1, { replay: replay.data, back: back.status, notifCount });
  const other = await sStu('GET', `/api/user/payments/${txnRef}`);
  check('học viên khác không xem được giao dịch của người khác (404)', other.status === 404, other.status);

  console.log(`\nKết quả: ${pass} đạt, ${fail} lỗi`);
})();
