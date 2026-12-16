<div align="center">

# EngPro

**Hệ thống học tiếng Anh trực tuyến tích hợp AI hỗ trợ học tập**

Nền tảng học và luyện thi IELTS · TOEFL · TOEIC cho học viên, giảng viên và quản trị viên

![Python](https://img.shields.io/badge/Python-3.13-3776AB?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-009688?logo=fastapi&logoColor=white)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-16-4169E1?logo=postgresql&logoColor=white)
![Google Gemini](https://img.shields.io/badge/AI-Google%20Gemini-8E75B2?logo=googlegemini&logoColor=white)
![Tailwind CSS](https://img.shields.io/badge/UI-Tailwind%20CSS-06B6D4?logo=tailwindcss&logoColor=white)

</div>

---

## Mục lục

1. [Giới thiệu](#giới-thiệu)
2. [Tính năng](#tính-năng)
3. [Công nghệ](#công-nghệ)
4. [Bắt đầu nhanh](#bắt-đầu-nhanh)
5. [Hướng dẫn cài đặt chi tiết](#hướng-dẫn-cài-đặt-chi-tiết)
6. [Cấu hình](#cấu-hình)
7. [Tài khoản dùng thử và hướng dẫn chấm](#tài-khoản-dùng-thử-và-hướng-dẫn-chấm)
8. [Kiểm thử](#kiểm-thử)
9. [Cấu trúc thư mục](#cấu-trúc-thư-mục)
10. [Bảo mật](#bảo-mật)
11. [Xử lý sự cố](#xử-lý-sự-cố)
12. [Dành cho nhóm phát triển](#dành-cho-nhóm-phát-triển)

---

## Giới thiệu

EngPro là website học và luyện thi ba chứng chỉ **IELTS, TOEFL và TOEIC**. Học viên học theo lộ trình band điểm với video bài giảng, tài liệu và bài kiểm tra sau mỗi bài; ngoài ra có bài test xếp loại đầu vào, test thử và kho luyện đề.

Hệ thống phục vụ ba vai trò: **học viên**, **giảng viên** và **quản trị viên**. Trợ lý AI dùng **Google Gemini** để giải thích câu làm sai, chấm bài viết, nhận xét quá trình học và trả lời câu hỏi ngay trong bài giảng.

---

## Tính năng

### Học viên

| Nhóm | Mô tả |
|---|---|
| Đăng ký và thanh toán | Đăng ký khóa học, thanh toán chuyển khoản hoặc VNPay, theo dõi tiến độ ở trang *Học tập của tôi* |
| Học bài giảng | Hệ thống ghi lại các đoạn video đã xem, phải xem đủ mới mở bài kiểm tra; có hạn nộp theo tuần |
| Làm bài | Bài kiểm tra, test thử, luyện đề với ba dạng câu: trắc nghiệm, True/False/Not Given, điền từ; có phần nghe và phần đọc |
| Kết quả | Tỉ lệ đúng theo kỹ năng và dạng câu, xem lại từng bài đã làm |
| Tương tác | Hỏi đáp dưới bài giảng, đánh giá khóa học, nhắn tin cho trung tâm và xem phản hồi ngay trên web |
| Tài khoản | Đổi mật khẩu có mã xác nhận qua email, xác thực hai lớp, xác nhận email, chọn ngôn ngữ giao diện và ngôn ngữ trả lời của AI |

### Trợ lý AI (Google Gemini)

- **Giải thích câu sai:** chỉ ra lý do, trích căn cứ trong bài đọc hoặc lời thoại.
- **Trợ lý học tập:** nhận xét quá trình học, điểm mạnh, điểm yếu và kế hoạch 7 ngày.
- **Chấm Writing** theo tiêu chí IELTS, TOEFL, TOEIC: sửa lỗi, viết đoạn mẫu, kiểm tra trùng lặp với bài khác trong hệ thống và dấu hiệu dùng AI (chỉ để tham khảo). Học viên được tự nhập đề riêng.
- **Hỏi đáp trong bài giảng** dựa trên tài liệu của giảng viên; không đưa đáp án bài kiểm tra, không viết hộ bài.
- **Soạn câu hỏi:** giảng viên dùng AI để tạo nháp câu hỏi từ bài đọc hoặc lời thoại.
- **Vận hành ổn định:** tự đổi model dự phòng khi quá tải, xoay vòng nhiều khóa API, hàng đợi giới hạn số lượt chạy song song, hạn mức theo người dùng và theo ngày.

### Giảng viên

- Soạn khóa học, bài giảng, tải video và tài liệu, gửi quản trị viên duyệt.
- Soạn bài kiểm tra, nhập hàng loạt câu hỏi từ văn bản hoặc Excel, xem thống kê từng câu.
- Theo dõi học viên, nhận xét, trả lời hỏi đáp, xác nhận học viên hoàn thành khóa học.

### Quản trị viên

- Duyệt khóa học và đăng ký học; quản lý giảng viên, học viên, danh mục, test thử và luyện đề.
- Thống kê doanh thu, học viên và số lượt dùng AI; quản lý đề Writing và danh sách bài viết cần xem lại.
- Trả lời tin nhắn liên hệ ngay trên web.

### Đa ngôn ngữ

Giao diện có tiếng Việt và tiếng Anh, đổi ở chân trang hoặc trong *Cài đặt tài khoản*. Bảng điều khiển giảng viên và quản trị viên hiện chỉ có tiếng Việt.

---

## Công nghệ

| Tầng | Công nghệ |
|---|---|
| Máy chủ | Python 3.13, FastAPI, Uvicorn (quản lý bằng [uv](https://docs.astral.sh/uv/)), mã nguồn trong `engpro_py/` |
| Cơ sở dữ liệu | PostgreSQL 16 (`psycopg` 3), phiên đăng nhập lưu trong CSDL |
| AI | Google Gemini qua `google-genai` |
| Email | `aiosmtplib` (Gmail SMTP) |
| Thanh toán | VNPay (sandbox) |
| Bảo mật | `bcrypt`, `pyotp` (2FA) |
| Xử lý tệp | `python-calamine`, `openpyxl`, `mammoth`, `pypdf` |
| Giao diện | Jinja2 dựng ở máy chủ, Tailwind CSS, JavaScript thuần; bản dịch gettext (`babel`) |
| Triển khai | Docker, Docker Compose |
| Kiểm thử | `pytest`, Playwright; bộ E2E và rà tĩnh viết bằng Node.js |

> [!NOTE]
> Máy chủ đã chuyển từ Node.js/Express sang Python. API và giao diện giữ nguyên, phiên đăng nhập cũ vẫn dùng được. Bản Node cũ vẫn để trong thư mục gốc (`server.js`...) và trên nhánh `node-backend` để đối chiếu hoặc quay lại, xem [Quay lại bản Node](#quay-lại-bản-node).

---

## Bắt đầu nhanh

### Cách 1. Docker Compose

> Yêu cầu: **Git** và **Docker** đang chạy. Không cần cài Python hay PostgreSQL.

```bash
git clone https://github.com/kanrezza/he_thong_website_hoc_tieng_anh_truc_tuyen_tich_hop_AI_engpro.git engpro
cd engpro
docker compose up --build
```

Mở <http://localhost:8080> khi thấy dòng `EngPro (Python) đã sẵn sàng`. Dữ liệu bàn giao được nạp tự động ở lần chạy đầu và giữ lại giữa các lần chạy, tách biệt với PostgreSQL có sẵn trên máy.

| Việc cần làm | Lệnh |
|---|---|
| Chạy nền / dừng | `docker compose up -d` / `docker compose down` |
| Đổi cổng (khi 8080 bận) | `COMPOSE_PORT=8090 docker compose up` |
| Làm lại từ dữ liệu ban đầu (**xóa** dữ liệu đã nhập) | `docker compose down -v` |

Muốn bật AI, email hay VNPay thì tạo `.env` như mục [Cấu hình](#cấu-hình); phần kết nối CSDL trong `.env` được bỏ qua khi chạy bằng Compose.

### Cách 2. Chạy trực tiếp bằng uv

> Yêu cầu: **Git**, **[uv](https://docs.astral.sh/uv/getting-started/installation/)** và **Docker** đang chạy. uv tự tải Python 3.13 nếu máy chưa có.

```bash
git clone https://github.com/kanrezza/he_thong_website_hoc_tieng_anh_truc_tuyen_tich_hop_AI_engpro.git engpro
cd engpro
uv sync --project engpro_py

# Tạo PostgreSQL 16 và nạp dữ liệu bàn giao
docker run -d --name engpro-postgres -e POSTGRES_PASSWORD=matkhau -e POSTGRES_DB=engpro -p 127.0.0.1:5433:5432 -v engpro-pgdata:/var/lib/postgresql/data postgres:16
docker cp db/engpro-demo.sql engpro-postgres:/tmp/engpro-demo.sql
docker exec engpro-postgres psql -U postgres -d engpro -v ON_ERROR_STOP=1 -f /tmp/engpro-demo.sql

# Cấu hình rồi chạy
cp .env.example .env      # sửa PGPORT=5433, PGPASSWORD=matkhau, thêm SESSION_SECRET
cd engpro_py && uv run python -m app
```

Mở <http://localhost:8080> và đăng nhập bằng một trong các [tài khoản dùng thử](#tài-khoản-dùng-thử-và-hướng-dẫn-chấm).

---

## Hướng dẫn cài đặt chi tiết

### Thành phần cần có

Để xem đầy đủ khóa học, video và tài liệu của bản bàn giao cần cả ba thành phần:

| Thành phần | Vai trò |
|---|---|
| Mã nguồn và thư viện Python (`engpro_py/`) | Chạy website và xử lý nghiệp vụ |
| `db/engpro-demo.sql` | Bản sao lưu đầy đủ: cấu trúc bảng, tài khoản, khóa học, bài giảng, tài liệu, đề và hoạt động học tập |
| `uploads/` | Video, tài liệu, ảnh và tệp đính kèm mà CSDL tham chiếu |

> [!IMPORTANT]
> Dùng **`db/engpro-demo.sql`** để xem nội dung bàn giao. Tệp `db/engpro.sql` chỉ chứa cấu trúc và dữ liệu mẫu ban đầu. Nhập bản sao lưu vào **database mới, trống**, giữ nguyên thư mục `uploads/`; không nhập nối tiếp hai tệp SQL.

### Bước 1. Tải mã nguồn và cài thư viện

Cài uv một lần (macOS / Linux: `curl -LsSf https://astral.sh/uv/install.sh | sh`, Windows: `powershell -c "irm https://astral.sh/uv/install.ps1 | iex"`), rồi:

```bash
git clone https://github.com/kanrezza/he_thong_website_hoc_tieng_anh_truc_tuyen_tich_hop_AI_engpro.git engpro
cd engpro
uv sync --project engpro_py
```

Nếu tải bằng **Code → Download ZIP**, giải nén toàn bộ rồi mở Terminal trong thư mục có `package.json` và chạy lệnh `uv sync` ở trên.

Node.js chỉ cần khi chạy bộ kiểm thử E2E, rà tĩnh hoặc bản Node cũ: cài Node.js `^20.19.0` hoặc `>=22.9.0` rồi chạy `npm ci`.

Không đổi tên hay di chuyển tệp trong `uploads/`: đường dẫn học liệu đã được lưu trong CSDL. Tệp nghe Listening (nếu có) nằm ở `uploads/audio/`; bản sao lưu hiện tại chưa có tệp nghe.

### Bước 2. Tạo PostgreSQL bằng Docker (chỉ làm lần đầu)

```bash
docker pull postgres:16
docker run -d --name engpro-postgres -e POSTGRES_PASSWORD=matkhau -e POSTGRES_DB=engpro -p 127.0.0.1:5433:5432 -v engpro-pgdata:/var/lib/postgresql/data postgres:16
```

PostgreSQL dùng cổng `5432` trong container và cổng `5433` trên máy. Volume `engpro-pgdata` giữ dữ liệu qua các lần khởi động lại. Kiểm tra sẵn sàng:

```bash
docker exec engpro-postgres pg_isready -U postgres -d engpro
```

Khi thấy `accepting connections` thì chuyển sang bước 3. Nếu máy đã có container hoặc PostgreSQL cài sẵn, xem [Máy đã có PostgreSQL](#máy-đã-có-postgresql-hoặc-container-cũ).

### Bước 3. Nạp bản sao lưu

```bash
docker cp db/engpro-demo.sql engpro-postgres:/tmp/engpro-demo.sql
docker exec engpro-postgres psql -U postgres -d engpro -v ON_ERROR_STOP=1 -f /tmp/engpro-demo.sql
```

Kiểm tra số lượng dữ liệu:

```bash
docker exec engpro-postgres psql -U postgres -d engpro -c "SELECT (SELECT COUNT(*) FROM courses) AS courses, (SELECT COUNT(*) FROM lectures) AS lectures, (SELECT COUNT(*) FROM materials) AS materials, (SELECT COUNT(*) FROM admin_tests) AS admin_tests;"
```

Kết quả mong đợi với bản sao lưu hiện tại:

| Khóa học | Bài giảng có video | Tài liệu | Đề test thử / luyện đề |
|---:|---:|---:|---:|
| 7 | 18 | 17 | 6 |

### Bước 4. Tạo tệp `.env`

```bash
cp .env.example .env            # macOS / Linux
```

```powershell
Copy-Item .env.example .env     # Windows PowerShell
```

Sửa các giá trị kết nối cho khớp container ở bước 2:

```env
PORT=8080
PGHOST=127.0.0.1
PGPORT=5433
PGUSER=postgres
PGPASSWORD=matkhau
PGDATABASE=engpro
APP_URL=http://localhost:8080
```

Tạo khóa phiên đăng nhập và thêm vào `.env` dưới dạng `SESSION_SECRET=<chuỗi vừa tạo>`:

```bash
uv run --project engpro_py python -c "import secrets; print(secrets.token_hex(48))"
```

> [!NOTE]
> Để trống `DATABASE_URL` khi dùng nhóm biến `PG*`. Nếu có `DATABASE_URL`, ứng dụng ưu tiên chuỗi này và có thể kết nối nhầm database.

### Bước 5. Khởi động

```bash
cd engpro_py
uv run python -m app            # chạy bình thường
uv run python -m app --reload   # tự khởi động lại khi sửa mã nguồn
```

Máy có npm thì dùng tắt `npm start` / `npm run dev` ở thư mục gốc, hai lệnh này gọi đúng các lệnh trên. Máy chủ tự đọc `.env` ở thư mục gốc; biến đã đặt sẵn trong môi trường được ưu tiên hơn giá trị trong tệp.

Mở <http://localhost:8080>. Website phải được mở qua máy chủ; mở trực tiếp tệp HTML bằng `file://` sẽ không có API và CSDL.

### Những lần chạy sau

```bash
docker start engpro-postgres
cd engpro_py && uv run python -m app
```

Không cần chạy lại `docker run`, không nạp lại SQL và không tạo lại `.env`. `uv run` tự cài thêm thư viện khi `engpro_py/uv.lock` thay đổi. Trên macOS có thể bấm đúp `Chay_EngPro.command` ở thư mục đồ án để làm cả hai bước (cổng 8081).

### Máy đã có PostgreSQL hoặc container cũ

**Đã có container `engpro-postgres`.** Xem cổng đang dùng bằng `docker port engpro-postgres 5432`. Nếu database `engpro` đã có dữ liệu cần giữ, khôi phục sang database mới:

```bash
docker exec engpro-postgres psql -U postgres -d postgres -c "CREATE DATABASE engpro_demo;"
docker cp db/engpro-demo.sql engpro-postgres:/tmp/engpro-demo.sql
docker exec engpro-postgres psql -U postgres -d engpro_demo -v ON_ERROR_STOP=1 -f /tmp/engpro-demo.sql
```

Sau đó đặt `PGDATABASE=engpro_demo` và `PGPORT`, `PGPASSWORD` tương ứng trong `.env`.

**Đã cài PostgreSQL trực tiếp:**

```bash
psql -h 127.0.0.1 -p 5432 -U postgres -d postgres -c "CREATE DATABASE engpro;"
psql -h 127.0.0.1 -p 5432 -U postgres -d engpro -v ON_ERROR_STOP=1 -f db/engpro-demo.sql
```

Bản dump được xuất bằng `pg_dump 16.14`, cần `psql` 16 đã cập nhật (từ 16.14).

### Khởi tạo database sạch (tùy chọn)

Chỉ dùng khi muốn tự tạo nội dung từ đầu: nạp `db/engpro.sql` vào database trống thay cho `db/engpro-demo.sql`. Sau đó có thể sinh dữ liệu demo gồm 5 khóa học IELTS/TOEIC/TOEFL (mỗi khóa 3 bài giảng kèm video, tài liệu, bài kiểm tra) cùng 6 đề test thử và luyện đề. Script không tạo tài khoản mới mà dùng các giảng viên có sẵn.

```bash
uv run --project engpro_py python engpro_py/tools/demo.py --video duong-dan/video.mp4 --doc duong-dan/tai-lieu.docx --teacher email-giang-vien@gmail.com
uv run --project engpro_py python engpro_py/tools/demo.py --remove      # xóa toàn bộ dữ liệu demo, kể cả tệp đã chép vào uploads/
```

Tùy chọn `--ielts-teacher <email>` đổi giảng viên đứng tên khóa IELTS (mặc định `hoang@gmail.com`).

---

## Cấu hình

Khóa học, video, tài liệu và bài kiểm tra **chạy được mà không cần** Gemini, SMTP hay VNPay. Các dịch vụ dưới đây chỉ cần khi muốn thử chức năng tương ứng. Danh sách đầy đủ và chú thích nằm trong [`.env.example`](.env.example).

| Biến | Bắt buộc | Mô tả |
|---|:---:|---|
| `PORT` | | Cổng máy chủ, mặc định `8080` |
| `SESSION_SECRET` | ✔ | Khóa ký cookie phiên, tối thiểu 32 ký tự (bắt buộc khi `NODE_ENV=production`) |
| `PGHOST` `PGPORT` `PGUSER` `PGPASSWORD` `PGDATABASE` | ✔ | Kết nối PostgreSQL |
| `DATABASE_URL` | | Thay cho nhóm `PG*`; khi đặt sẽ được ưu tiên |
| `APP_URL` | | Địa chỉ website, dùng trong liên kết của email |
| `GEMINI_API_KEY` / `GEMINI_API_KEYS` | | Khóa Google Gemini, tạo tại [Google AI Studio](https://aistudio.google.com/apikey); nhiều khóa cách nhau bởi dấu phẩy |
| `GEMINI_MODEL` / `GEMINI_MODEL_FALLBACKS` | | Model chính và các model dự phòng |
| `AI_LIMIT_EXPLAIN` `AI_LIMIT_INSIGHTS` `AI_LIMIT_WRITING` `AI_LIMIT_GENERATE` `AI_LIMIT_ASK` | | Hạn mức lượt AI mỗi người mỗi ngày |
| `AI_DAILY_TOTAL` | | Trần tổng lượt AI của website mỗi ngày |
| `AI_PROVIDER=mock` | | AI trả dữ liệu mẫu, chỉ dùng khi phát triển và kiểm thử |
| `SMTP_HOST` `SMTP_PORT` `SMTP_USER` `SMTP_PASS` `MAIL_FROM` | | Gửi email thật; để trống thì nội dung thư in ra cửa sổ máy chủ |
| `CONTACT_EMAIL` | | Hộp thư nhận tin nhắn liên hệ |
| `MAIL_REDIRECT_TO` / `MAIL_REDIRECT_ONLY` | | Chuyển hướng thư về hộp thư thử khi phát triển |
| `VNP_TMN_CODE` `VNP_HASH_SECRET` `VNP_URL` | | Thanh toán VNPay sandbox; IPN cần địa chỉ công khai |
| `VIDEO_MAX_MB` | | Dung lượng video tối đa, mặc định 500 MB |
| `TRUST_PROXY` `NODE_ENV` | | Dùng khi triển khai sau reverse proxy / môi trường production |

Sau khi sửa `.env`, khởi động lại máy chủ.

---

## Tài khoản dùng thử và hướng dẫn chấm

Có sẵn trong bản sao lưu bàn giao, cùng mật khẩu `123456`:

| Vai trò | Email |
|---|---|
| Quản trị viên | `admin@gmail.com` |
| Giảng viên | `hoang@gmail.com` |
| Học viên | `danh@gmail.com` |

**Xem toàn bộ nội dung bằng quản trị viên** (phù hợp cho giảng viên chấm dự án):

1. Đăng nhập `admin@gmail.com`.
2. Vào **Quản lý khóa học**, chọn khóa cần xem bằng tên khóa hoặc nút **Xem nội dung**.
3. Mở bài giảng, chọn **Xem video** và mở tài liệu đính kèm. Quản trị viên không cần đăng ký từng khóa.

**Kiểm tra theo luồng học viên:**

1. Đăng nhập `danh@gmail.com` hoặc tạo tài khoản học viên mới.
2. Vào **Học tập của tôi** và mở khóa đã được kích hoạt.
3. Với khóa chưa đăng ký: gửi đăng ký, sau đó quản trị viên duyệt trong phần quản lý đăng ký.
4. Học bài, phát và tua video, tải tài liệu. Bài tiếp theo có thể bị khóa theo tiến độ hoặc kết quả bài kiểm tra trước; đây là điều kiện của lộ trình học.

Giảng viên chỉ quản lý và xem các khóa do mình phụ trách.

---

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

---

## Cấu trúc thư mục

```text
engpro/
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

---

## Bảo mật

- Mật khẩu băm bằng **bcrypt**; hỗ trợ **xác thực hai lớp** (TOTP), giới hạn đăng nhập sai, hủy các phiên khác khi đổi mật khẩu.
- Video, tài liệu và CV được phục vụ qua API có **kiểm tra quyền**. Cơ chế này không bảo vệ bản sao tệp đã đưa lên repository công khai.
- Mọi nội dung người dùng nhập đều được **thoát ký tự** trước khi hiển thị để chống XSS; truy vấn CSDL dùng tham số hóa.
- Dữ liệu AI trả về được máy chủ **kiểm tra từng trường** trước khi lưu và hiển thị.
- Callback VNPay được **xác thực chữ ký** và số tiền, chống ghi nhận trùng.
- Tệp `.env` chứa khóa bí mật nằm trong `.gitignore`, không đưa lên GitHub.

---

## Xử lý sự cố

| Hiện tượng | Cách xử lý |
|---|---|
| Chỉ thấy dữ liệu mẫu, thiếu nội dung bàn giao | Kiểm tra đã nạp `db/engpro-demo.sql` vào đúng database (lệnh đếm ở bước 3); khởi động lại máy chủ sau khi sửa `.env` |
| Đã sửa `PGDATABASE` nhưng vẫn dùng dữ liệu cũ | Kiểm tra `DATABASE_URL`, biến này được ưu tiên hơn nhóm `PG*` |
| Lỗi `401` / `403` khi xem nội dung | Quản trị viên xem từ **Quản lý khóa học**; học viên cần đăng ký đã kích hoạt; giảng viên chỉ xem khóa của mình |
| Có bài giảng nhưng video / tài liệu báo không tìm thấy | Kiểm tra đủ tệp trong `uploads/videos/`, `uploads/materials/`, đúng tên và vị trí |
| Bài tiếp theo bị khóa | Hoàn thành điều kiện của bài trước; không cần nạp lại CSDL |
| Nạp SQL báo bảng đã tồn tại hoặc trùng khóa | Database đã có dữ liệu; khôi phục sang database mới |
| Nạp SQL báo không hiểu `\restrict` / `\unrestrict` | `psql` quá cũ; dùng PostgreSQL 16.14 trở lên (`docker pull postgres:16`) |
| Cổng `5433` đã bị dùng | Tạo container với `-p 127.0.0.1:5434:5432` và đặt `PGPORT=5434` |
| `uv: command not found` | Cài uv theo bước 1 rồi mở lại Terminal |
| Máy chủ báo `Không kết nối được PostgreSQL` | Container chưa chạy (`docker start engpro-postgres`) hoặc sai `PG*` trong `.env`; máy chủ vẫn mở và tự kết nối lại khi CSDL sẵn sàng |
| Nút AI bị ẩn hoặc báo chưa bật | Chưa cấu hình `GEMINI_API_KEY`; hoặc đặt `AI_PROVIDER=mock` để thử bằng dữ liệu mẫu |

---

## Dành cho nhóm phát triển

### Cập nhật dữ liệu bàn giao

Khi thêm khóa học, bài giảng, video hoặc tài liệu, cần xuất lại CSDL và đưa cả tệp mới trong `uploads/` lên GitHub:

```bash
docker exec engpro-postgres pg_dump -U postgres -d engpro --no-owner --no-privileges --exclude-table-data=public.user_sessions --exclude-table-data=public.email_codes > db/engpro-demo.sql.tmp && mv db/engpro-demo.sql.tmp db/engpro-demo.sql
```

Lệnh ghi ra tệp tạm và chỉ thay bản cũ khi `pg_dump` thành công; dữ liệu phiên đăng nhập và mã xác nhận không được xuất. Commit cùng lúc `db/engpro-demo.sql`, tệp mới trong `uploads/` và thay đổi mã nguồn liên quan. Nếu đổi tài khoản thử, cập nhật lại mục [Tài khoản dùng thử](#tài-khoản-dùng-thử-và-hướng-dẫn-chấm).

### Đa ngôn ngữ

Template và JavaScript viết bằng tiếng Việt; bản dịch tiếng Anh nằm trong một tệp gettext duy nhất, [`messages.po`](engpro_py/app/locale/en/LC_MESSAGES/messages.po) (mở được bằng Poedit). Máy chủ dịch sẵn trang trước khi gửi (`app/i18n.py`), trình duyệt dịch phần chữ do JavaScript thêm vào sau (`static/js/i18n.js`).

Lựa chọn lưu trong cookie `engpro_lang` và cột `users.ui_language`; ngôn ngữ trả lời của AI lưu riêng ở `users.ai_language` (mặc định tiếng Anh). Tìm chữ chưa dịch:

```bash
cd engpro_py && uv run python tools/i18n_missing.py
```

Với chữ do JavaScript thêm vào: bật English rồi gõ `EngProI18n.missing()` trong Console của trình duyệt.

---

<div align="center">

Đồ án liên ngành · Nhóm 6

</div>
