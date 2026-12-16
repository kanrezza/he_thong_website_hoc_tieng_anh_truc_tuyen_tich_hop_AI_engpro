# Kiểm thử và phát triển

## Kiểm thử

Dự án có bộ kiểm thử đơn vị, rà tĩnh giao diện và kiểm thử đầu-cuối (E2E) qua API.

### Kiểm thử không cần CSDL

```bash
cd engpro_py && uv run pytest   # đơn vị: model dự phòng, thử lại, hàng đợi AI (Gemini giả), chữ ký VNPay, đọc file câu hỏi...
node tests/static-audit.js      # lỗi cú pháp JS, liên kết hỏng, gọi API không tồn tại, id phần tử không có
```

### Kiểm thử E2E

Các bộ E2E chạy trên một **PostgreSQL riêng bị xóa sạch mỗi lần chạy**, không chạm tới dữ liệu thật. Runner `tests/run-suite.sh` cần `zsh`, Docker, `curl`, `lsof`, `pkill` (macOS hoặc Linux/WSL).

Tạo container kiểm thử (một lần):

```bash
docker run -d --name engpro-pg-test -e POSTGRES_PASSWORD=testpass -e POSTGRES_DB=engpro -p 127.0.0.1:55432:5432 postgres:16
```

Chạy một bộ:

```bash
tests/run-suite.sh e2e-core.js
```

Chạy tất cả:

```bash
for t in e2e-core e2e-security e2e-regression e2e-notifications e2e-password e2e-pending e2e-contact e2e-ai-off e2e-ai; do echo "== $t"; tests/run-suite.sh $t.js; done
```

Test giao diện bằng Playwright dùng cùng container, tự tạo CSDL `engpro_ui` và tự bật máy chủ riêng (cần Google Chrome, hoặc chạy `uv run playwright install chromium`):

```bash
cd engpro_py && uv run pytest tests_ui
```

Runner tự khởi tạo lại schema, chạy máy chủ Python thử ở cổng `8099` và tự đặt cấu hình riêng cho từng bộ (VNPay thử nghiệm, AI giả lập), nên không cần truyền thêm biến môi trường. Thêm `SERVER=node` để chạy cùng bộ với bản Node cũ (`AUDIT_SERVER=node` với `static-audit.js`). Kết quả chi tiết lưu ở `tests/out-<tên bộ>.log`.

| Bộ kiểm thử | Phạm vi | Số ca |
|---|---|---:|
| `engpro_py/tests` (pytest) | Đổi model dự phòng, thử lại, xoay vòng khóa, hàng đợi AI; ép kiểu kiểu JS, chữ ký VNPay, đọc file câu hỏi, phiên, CSDL; trang Jinja2 ở mọi trạng thái; bản dịch tiếng Anh | 141 |
| `engpro_py/tests_ui` (Playwright) | Luồng học viên trên trình duyệt thật: đăng ký, ghi danh, học, làm bài, kết quả, test xếp loại, Writing, đổi ngôn ngữ, giao diện điện thoại | 18 |
| `static-audit.js` | Rà tĩnh 23 trang, 60 tệp JS, 213 route | — |
| `e2e-core.js` | Luồng chính: tài khoản, soạn khóa, duyệt, đăng ký, học, làm bài, kết quả, phân quyền | 58 |
| `e2e-security.js` | Dò mật khẩu, 2FA, phiên, phân quyền, SQL injection, tệp độc hại, chữ ký VNPay | 31 |
| `e2e-regression.js` | Hồi quy: hạn mức chấm Writing, băm bcrypt khi đổi mật khẩu | 8 |
| `e2e-notifications.js` | Thông báo cho học viên và giảng viên | 23 |
| `e2e-password.js` | Đổi và đặt lại mật khẩu | 15 |
| `e2e-pending.js` | Tài khoản chờ duyệt | 5 |
| `e2e-contact.js` | Form liên hệ và phản hồi | 15 |
| `e2e-ai-off.js` | Hành vi khi chưa bật AI | 6 |
| `e2e-ai.js` | Toàn bộ tính năng AI với dữ liệu mẫu | 103 |
| **Tổng** | | **423** |

### Quay lại bản Node

Bản Node vẫn chạy được trên cùng CSDL và cùng phiên đăng nhập. Nhánh `node-backend` giữ nguyên mã nguồn ngay trước khi chuyển sang Python, đủ cả máy chủ lẫn giao diện. Mở nhánh này ở một thư mục riêng:

```bash
git worktree add ../engpro-node node-backend
cd ../engpro-node && cp ../engpro/.env . && npm ci && npm run dev   # thay ../engpro bằng tên thư mục dự án
```

Trên nhánh chính, `npm run start:node` chỉ còn dùng để đối chiếu API: mọi trang đã chuyển sang Jinja2 nên không còn tệp HTML để bản Node phục vụ.

## Cấu trúc thư mục

```text
engpro/
├── docs/                # Tài liệu cài đặt, kiểm thử và phát triển
├── engpro_py/           # Máy chủ Python (FastAPI), xem engpro_py/README.md
│   ├── app/             # main.py, các router API, AI, VNPay, email, CSDL
│   │   ├── templates/   # Trang Jinja2: layouts, partials, pages, dashboard
│   │   ├── locale/      # Bản dịch tiếng Anh (gettext)
│   │   └── static/      # CSS Tailwind build sẵn, JavaScript riêng của từng trang
│   ├── tests/           # pytest
│   ├── tests_ui/        # Test giao diện bằng Playwright
│   └── tools/           # Dữ liệu demo, build CSS, tìm chữ chưa dịch, bảng route
├── server.js, db.js, ai.js, mailer.js, vnpay.js   # Bản Node cũ, giữ để đối chiếu (SERVER=node)
├── js/                  # JavaScript dùng chung cho nhiều trang
├── data/                # Ngân hàng câu hỏi test xếp loại
├── db/
│   ├── engpro.sql       # Cấu trúc CSDL và dữ liệu mẫu ban đầu
│   ├── engpro-demo.sql  # Bản sao lưu đầy đủ dữ liệu bàn giao
│   └── eer.png          # Sơ đồ quan hệ thực thể
├── tests/               # Rà tĩnh và E2E (Node.js)
├── uploads/             # Video, tài liệu, ảnh đại diện, CV, audio
├── Dockerfile           # Image máy chủ Python
└── docker-compose.yml   # Máy chủ + PostgreSQL có sẵn dữ liệu bàn giao
```

## Dành cho nhóm phát triển

### Cập nhật dữ liệu bàn giao

Khi thêm khóa học, bài giảng, video hoặc tài liệu, cần xuất lại CSDL và đưa cả tệp mới trong `uploads/` lên GitHub:

```bash
docker exec engpro-postgres pg_dump -U postgres -d engpro --no-owner --no-privileges --exclude-table-data=public.user_sessions --exclude-table-data=public.email_codes > db/engpro-demo.sql.tmp && mv db/engpro-demo.sql.tmp db/engpro-demo.sql
```

Lệnh ghi ra tệp tạm và chỉ thay bản cũ khi `pg_dump` thành công; dữ liệu phiên đăng nhập và mã xác nhận không được xuất. Commit cùng lúc `db/engpro-demo.sql`, tệp mới trong `uploads/` và thay đổi mã nguồn liên quan. Nếu đổi tài khoản thử, cập nhật lại mục [Tài khoản dùng thử](../README.md#tài-khoản-dùng-thử).

### Đa ngôn ngữ

Template và JavaScript viết bằng tiếng Việt; bản dịch tiếng Anh nằm trong một tệp gettext duy nhất, [`messages.po`](../engpro_py/app/locale/en/LC_MESSAGES/messages.po) (mở được bằng Poedit). Máy chủ dịch sẵn trang trước khi gửi (`app/i18n.py`), trình duyệt dịch phần chữ do JavaScript thêm vào sau (`static/js/i18n.js`).

Lựa chọn lưu trong cookie `engpro_lang` và cột `users.ui_language`; ngôn ngữ trả lời của AI lưu riêng ở `users.ai_language` (mặc định tiếng Anh). Tìm chữ chưa dịch:

```bash
cd engpro_py && uv run python tools/i18n_missing.py
```

Với chữ do JavaScript thêm vào: bật English rồi gõ `EngProI18n.missing()` trong Console của trình duyệt.

## Bảo mật

- Mật khẩu băm bằng **bcrypt**; hỗ trợ **xác thực hai lớp** (TOTP), giới hạn đăng nhập sai, hủy các phiên khác khi đổi mật khẩu.
- Video, tài liệu và CV được phục vụ qua API có **kiểm tra quyền**. Cơ chế này không bảo vệ bản sao tệp đã đưa lên repository công khai.
- Mọi nội dung người dùng nhập đều được **thoát ký tự** trước khi hiển thị để chống XSS; truy vấn CSDL dùng tham số hóa.
- Dữ liệu AI trả về được máy chủ **kiểm tra từng trường** trước khi lưu và hiển thị.
- Callback VNPay được **xác thực chữ ký** và số tiền, chống ghi nhận trùng.
- Tệp `.env` chứa khóa bí mật nằm trong `.gitignore`, không đưa lên GitHub.
