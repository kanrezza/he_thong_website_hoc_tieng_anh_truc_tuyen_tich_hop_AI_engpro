# Cài đặt và cấu hình

Cách nhanh nhất là Docker Compose, xem [README](../README.md#chạy-nhanh). Trang này dành cho cài đặt trực tiếp, cấu hình và xử lý sự cố.

## Cài đặt trực tiếp bằng uv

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

## Cấu hình

Khóa học, video, tài liệu và bài kiểm tra **chạy được mà không cần** Gemini, SMTP hay VNPay. Các dịch vụ dưới đây chỉ cần khi muốn thử chức năng tương ứng. Danh sách đầy đủ và chú thích nằm trong [`.env.example`](../.env.example).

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

## Xem và chấm nội dung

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
