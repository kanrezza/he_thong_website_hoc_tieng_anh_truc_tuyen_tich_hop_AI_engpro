# EngPro – Hệ thống học tiếng Anh trực tuyến tích hợp AI hỗ trợ học tập

EngPro là website học và luyện thi ba chứng chỉ IELTS, TOEFL và TOEIC. Học viên học theo lộ trình band điểm với video bài giảng, tài liệu và bài kiểm tra sau mỗi bài. Ngoài ra còn có bài test xếp loại đầu vào, test thử và kho luyện đề. Hệ thống phục vụ ba vai trò là học viên, giảng viên và quản trị viên. Trợ lý AI dùng Google Gemini để giải thích câu làm sai, chấm bài viết, nhận xét quá trình học và trả lời câu hỏi ngay trong bài giảng.

## Tính năng chính

**Học viên**
- Đăng ký khóa học, thanh toán chuyển khoản hoặc VNPay, theo dõi tiến độ ở trang Học tập của tôi.
- Học video bài giảng. Hệ thống ghi lại các đoạn đã xem, phải xem đủ mới mở được bài kiểm tra. Có hạn nộp theo tuần.
- Làm bài kiểm tra, test thử, luyện đề với ba dạng câu: trắc nghiệm, True/False/Not Given và điền từ. Có phần nghe (audio) và phần đọc (bài đọc).
- Xem kết quả học tập, tỉ lệ đúng theo kỹ năng và dạng câu, xem lại từng bài đã làm.
- Hỏi đáp dưới bài giảng với giảng viên, đánh giá khóa học, nhắn tin cho trung tâm và xem câu trả lời ngay trên web.
- Cài đặt tài khoản: đổi mật khẩu (cần mã xác nhận gửi về email đăng ký), xác thực hai lớp, xác nhận email, ngôn ngữ giao diện, bật hoặc tắt trợ lý AI trả lời bằng tiếng Anh.

**Trợ lý AI (Google Gemini)**
- Giải thích vì sao làm sai một câu, trích căn cứ trong bài đọc hoặc lời thoại.
- Trợ lý học tập: nhận xét quá trình học, chỉ ra điểm mạnh, điểm yếu và kế hoạch 7 ngày.
- Chấm bài Writing theo tiêu chí của IELTS, TOEFL, TOEIC, sửa lỗi và viết đoạn mẫu. Kèm kiểm tra trùng lặp với các bài khác trong hệ thống và dấu hiệu dùng AI (chỉ để tham khảo). Học viên được tự nhập đề riêng.
- Hỏi đáp trong bài giảng dựa trên tài liệu của giảng viên. Không đưa đáp án bài kiểm tra, không viết hộ bài.
- Giảng viên dùng AI để soạn nháp câu hỏi từ bài đọc hoặc lời thoại.

**Giảng viên**
- Soạn khóa học, bài giảng, tải video và tài liệu, rồi gửi admin duyệt.
- Soạn bài kiểm tra, nhập nhiều câu hỏi cùng lúc từ văn bản hoặc Excel, xem thống kê từng câu.
- Theo dõi học viên, nhận xét, trả lời hỏi đáp, xác nhận học viên hoàn thành khóa học.

**Quản trị viên**
- Duyệt khóa học và đăng ký học, quản lý giảng viên, học viên, danh mục, test thử và luyện đề.
- Thống kê doanh thu, học viên và số lượt dùng AI. Quản lý đề Writing và danh sách bài viết cần xem lại.
- Trả lời tin nhắn liên hệ ngay trên web.

## Công nghệ

- Node.js nhánh 20 từ 20.19, hoặc từ 22.9 trở lên; Express
- PostgreSQL (thư viện `pg`), phiên đăng nhập lưu trong cơ sở dữ liệu (`connect-pg-simple`)
- Google Gemini qua thư viện `@google/genai`
- Gửi email bằng `nodemailer` (Gmail SMTP)
- `bcrypt`, `otpauth`, `multer`, `xlsx`, `mammoth`, `pdf-parse`, `compression`
- Giao diện: HTML, Tailwind CSS, JavaScript thuần

## Cài đặt và chạy đầy đủ khóa học, video, tài liệu

Để xem nguyên dữ liệu của bản bàn giao, cần cả ba thành phần:

| Thành phần | Nội dung |
|---|---|
| Mã nguồn và thư viện Node.js | Chạy website và xử lý nghiệp vụ |
| `db/engpro-demo.sql` | Bản sao lưu đầy đủ: cấu trúc bảng, tài khoản, khóa học, bài giảng, tài liệu, đề và hoạt động học tập tại thời điểm xuất |
| `uploads/` | Các tệp video, tài liệu, ảnh và tệp đính kèm được database tham chiếu |

**Dùng `db/engpro-demo.sql` để xem đầy đủ nội dung đã có.** Tệp `db/engpro.sql` chỉ phục vụ khởi tạo cấu trúc và dữ liệu mẫu ban đầu. Nhập bản sao lưu đầy đủ vào **database mới, trống**, giữ nguyên thư mục `uploads/`; không nhập nối tiếp hai tệp SQL và không chạy lại lệnh tạo demo trong quy trình này.

Các bước dưới đây chạy ứng dụng Node.js trên máy, còn PostgreSQL chạy bằng Docker. Máy cần cài Git, Node.js theo phiên bản ở mục Công nghệ và Docker đang hoạt động. Nếu đã cài PostgreSQL trực tiếp, xem phương án thay thế ở cuối phần cài đặt.

### 1. Tải đủ mã nguồn và học liệu

Mở Terminal trên macOS/Linux hoặc PowerShell trên Windows, chạy:

```bash
git clone https://github.com/kanrezza/he_thong_website_hoc_tieng_anh_truc_tuyen_tich_hop_AI_engpro.git engpro
cd engpro
npm ci
```

`npm ci` cài thư viện theo `package-lock.json`. Nếu tải bằng **Code → Download ZIP**, giải nén toàn bộ rồi mở Terminal ngay trong thư mục có `package.json`, sau đó chạy `npm ci`.

Sau khi tải, cần giữ cấu trúc:

```text
engpro/
├── package.json
├── package-lock.json
├── .env.example
├── server.js
├── db/
│   ├── engpro-demo.sql
│   └── engpro.sql
└── uploads/
    ├── videos/
    ├── materials/
    ├── avatars/
    └── cv/
```

`uploads/videos/` chứa video bài giảng, `uploads/materials/` chứa tài liệu. Tệp nghe của phần Listening, nếu có, được lưu trong `uploads/audio/`; bản sao lưu hiện tại chưa có tệp nghe nên chưa có thư mục này trong bộ tệp bàn giao. Git clone hoặc tải ZIP của toàn bộ repository sẽ lấy các tệp đã có cùng mã nguồn. Không đổi tên, di chuyển hoặc chỉ tải riêng các tệp HTML: đường dẫn học liệu đã được lưu trong database.

### 2. Tạo PostgreSQL bằng Docker — chỉ làm lần đầu

Mở Docker Desktop nếu dùng macOS/Windows. Các lệnh Docker dưới đây được viết mỗi lệnh trên một dòng, dùng được cả Terminal và PowerShell.

Tải image PostgreSQL 16, rồi tạo container cùng database `engpro`:

```bash
docker pull postgres:16
docker run -d --name engpro-postgres -e POSTGRES_PASSWORD=matkhau -e POSTGRES_DB=engpro -p 127.0.0.1:5433:5432 -v engpro-pgdata:/var/lib/postgresql/data postgres:16
```

Trong hướng dẫn này, PostgreSQL dùng cổng `5432` bên trong container và cổng `5433` trên máy. Volume `engpro-pgdata` giữ dữ liệu qua các lần dừng, mở lại container.

Kiểm tra database đã sẵn sàng:

```bash
docker exec engpro-postgres pg_isready -U postgres -d engpro
```

Khi thấy `accepting connections`, chuyển sang bước 3. Nếu database còn đang khởi tạo, chờ vài giây rồi chạy lại lệnh kiểm tra.

Nếu đã có container `engpro-postgres` hoặc database có dữ liệu, không cần xóa chúng. Xem mục **Máy đã có PostgreSQL hoặc container cũ** bên dưới để chọn đúng kết nối hoặc khôi phục vào một database khác.

### 3. Nhập bản sao lưu có đầy đủ dữ liệu

Đứng trong thư mục dự án, chép bản sao lưu vào container và khôi phục:

```bash
docker cp db/engpro-demo.sql engpro-postgres:/tmp/engpro-demo.sql
docker exec engpro-postgres psql -U postgres -d engpro -v ON_ERROR_STOP=1 -f /tmp/engpro-demo.sql
```

Lệnh thứ hai tạo các bảng, nạp dữ liệu và khôi phục chỉ mục, khóa ngoại, bộ đếm ID. `ON_ERROR_STOP=1` dừng khi gặp lỗi; chỉ tiếp tục khi lệnh kết thúc thành công. Không chạy lại lệnh nhập vào database vừa khôi phục xong.

Kiểm tra nhanh số lượng dữ liệu:

```bash
docker exec engpro-postgres psql -U postgres -d engpro -c "SELECT (SELECT COUNT(*) FROM courses) AS courses, (SELECT COUNT(*) FROM lectures) AS lectures, (SELECT COUNT(*) FROM materials) AS materials, (SELECT COUNT(*) FROM admin_tests) AS admin_tests;"
```

Với bản sao lưu đang đính kèm, kết quả là:

| Khóa học | Bài giảng có video | Tài liệu | Đề test thử/luyện đề |
|---:|---:|---:|---:|
| 7 | 18 | 17 | 6 |

Số liệu này mô tả bản sao lưu hiện tại; có thể thay đổi nếu nhóm cập nhật dữ liệu bàn giao. Các tệp video và tài liệu vẫn nằm trong `uploads/`, không nằm bên trong tệp SQL.

### 4. Tạo `.env` để ứng dụng kết nối đúng database

Sao chép tệp cấu hình mẫu **lần đầu**. Nếu đã có `.env`, mở và sửa tệp đó thay vì chép đè.

macOS/Linux:

```bash
cp .env.example .env
```

Windows PowerShell:

```powershell
Copy-Item .env.example .env
```

Mở `.env`, đặt các giá trị PostgreSQL đúng với container ở bước 2:

```env
PORT=8080
PGHOST=127.0.0.1
PGPORT=5433
PGUSER=postgres
PGPASSWORD=matkhau
PGDATABASE=engpro
APP_URL=http://localhost:8080
```

Giữ dòng `DATABASE_URL` ở dạng chú thích hoặc bỏ trống khi dùng nhóm biến `PG*`. Nếu có `DATABASE_URL`, ứng dụng sẽ ưu tiên chuỗi này và có thể kết nối nhầm database cũ dù đã sửa `PGDATABASE`.

Tạo khóa phiên đăng nhập:

```bash
node -e "console.log(require('crypto').randomBytes(48).toString('hex'))"
```

Chép chuỗi vừa tạo vào `.env` thành một dòng `SESSION_SECRET=chuoi_vua_tao`, rồi lưu tệp. Khóa này do người chạy tự tạo; giữ ổn định qua các lần khởi động. `.env` chứa cấu hình riêng của máy và đã được Git bỏ qua.

**Khóa học, video, tài liệu và bài kiểm tra chạy được mà chưa cần khóa Gemini, SMTP hay VNPay.** Các dịch vụ này được cấu hình riêng khi muốn thử chức năng tương ứng:

| Chức năng | Cấu hình và cách thử |
|---|---|
| AI trả lời thật | Điền `GEMINI_API_KEY`; có thể chọn model bằng `GEMINI_MODEL`. Tạo khóa tại [Google AI Studio](https://aistudio.google.com/apikey) |
| Thử luồng AI bằng dữ liệu mẫu | Đặt `AI_PROVIDER=mock`; phản hồi mẫu dùng để kiểm tra luồng xử lý, không phải kết quả chấm thật của Gemini |
| Gửi email thật | Điền `SMTP_USER`, `SMTP_PASS` bằng tài khoản và mật khẩu ứng dụng Gmail của người chạy |
| Chuyển hướng thư khi thử | `MAIL_REDIRECT_TO`, `MAIL_REDIRECT_ONLY`; xem chú thích trong `.env.example` để biết thư chuyển về hộp nào |
| Thanh toán VNPay sandbox | Điền `VNP_TMN_CODE`, `VNP_HASH_SECRET`; IPN cần địa chỉ công khai để VNPay gọi về, không dùng trực tiếp `localhost` |
| Giới hạn lượt AI | Các biến `AI_LIMIT_*`, `AI_DAILY_TOTAL` trong `.env.example` |

Khi chưa cấu hình Gemini, các nút AI có thể ẩn hoặc báo chưa bật. Khi chưa cấu hình SMTP, nội dung thư được in ra cửa sổ chạy máy chủ. Khi chưa cấu hình VNPay, vẫn có thể thử đăng ký và duyệt chuyển khoản thủ công. Sau khi thay `.env`, dừng và chạy lại máy chủ.

### 5. Khởi động website

```bash
npm start
```

Mở [http://localhost:8080](http://localhost:8080) trên trình duyệt của chính máy đang chạy ứng dụng. Giữ Terminal này hoạt động; nhấn `Ctrl+C` để dừng. `localhost` không phải địa chỉ để một máy khác truy cập.

Phải mở website qua địa chỉ trên. Trang GitHub chỉ lưu mã nguồn; mở trực tiếp `index.html` bằng `file://` không chạy được phần API và database. Khi phát triển, có thể dùng `npm run dev` để máy chủ tự khởi động lại khi sửa mã nguồn.

### 6. Đăng nhập và xem đủ video, tài liệu

Ba tài khoản thử dưới đây đã có trong **bản sao lưu bàn giao hiện tại**, cùng mật khẩu `123456`:

| Vai trò | Email đăng nhập | Mật khẩu |
|---|---|---|
| Quản trị viên | `admin@gmail.com` | `123456` |
| Giảng viên | `hoang@gmail.com` | `123456` |
| Học viên | `danh@gmail.com` | `123456` |

Các địa chỉ này dùng để đăng nhập thử. Khi kiểm tra gửi email thật, dùng hộp thư do người chạy quản lý. Nếu nhóm đổi tài khoản hoặc mật khẩu trong một bản backup mới, cần cung cấp lại thông tin tương ứng; việc chuyển sang máy khác không tự đặt lại mật khẩu.

**Cách xem toàn bộ nội dung bằng quản trị viên — phù hợp để giảng viên chấm dự án:**

1. Đăng nhập `admin@gmail.com`.
2. Vào **Quản lý khóa học**, chọn khóa cần kiểm tra bằng tên khóa hoặc nút **Xem/Xem nội dung**.
3. Mở các bài giảng, chọn **Xem video** và mở liên kết tài liệu đính kèm.
4. Kiểm tra một vài khóa khác để đối chiếu đủ nội dung đã khôi phục. Quản trị viên xem được nội dung các khóa từ giao diện quản lý này, không cần đăng ký học từng khóa.

**Cách kiểm tra theo luồng học viên:**

1. Đăng nhập `danh@gmail.com` hoặc tạo tài khoản học viên mới.
2. Vào **Học tập của tôi** và mở khóa đã được kích hoạt.
3. Với khóa chưa đăng ký, gửi đăng ký; quản trị viên vào phần quản lý đăng ký để duyệt trước khi học viên vào học. Trong database, đăng ký phải ở trạng thái `active` hoặc `completed` mới có quyền xem video và tải tài liệu.
4. Trong trang học, mở bài giảng, phát và tua video, tải tài liệu. Bài tiếp theo có thể bị khóa theo tiến độ hoặc kết quả bài kiểm tra của bài trước; đây là điều kiện của lộ trình học.

Giảng viên đăng nhập để quản lý, xem video và tài liệu trong những khóa do mình phụ trách. Hãy thử đủ ba vai trò để kiểm tra cả phần quản lý và phần học tập.

### 7. Những lần mở lại dự án

Mở Docker, đứng trong thư mục dự án rồi chạy:

```bash
docker start engpro-postgres
npm start
```

Không cần chạy lại `docker run`, không nhập lại SQL và không tạo lại `.env`. Nếu mã nguồn vừa được cập nhật và `package-lock.json` thay đổi, chạy `npm ci` trước `npm start`.

### Máy đã có PostgreSQL hoặc container cũ

**Đã có container `engpro-postgres`:** khởi động rồi xem cổng đang dùng:

```bash
docker start engpro-postgres
docker port engpro-postgres 5432
```

Nếu database `engpro` đã chứa dữ liệu cần giữ và muốn nhập lại bản bàn giao, tạo database khác, ví dụ `engpro_demo`, rồi khôi phục vào đó:

```bash
docker exec engpro-postgres psql -U postgres -d postgres -c "CREATE DATABASE engpro_demo;"
docker cp db/engpro-demo.sql engpro-postgres:/tmp/engpro-demo.sql
docker exec engpro-postgres psql -U postgres -d engpro_demo -v ON_ERROR_STOP=1 -f /tmp/engpro-demo.sql
```

Sau đó đặt `PGDATABASE=engpro_demo`, `PGPORT` bằng cổng trên máy vừa kiểm tra và `PGPASSWORD` bằng mật khẩu đã dùng khi tạo container. Nếu tên `engpro_demo` cũng đã tồn tại, chọn một tên database mới khác. Không cần xóa database hay volume cũ.

**Đã cài PostgreSQL trực tiếp:** có thể bỏ qua bước tạo Docker và dùng `psql` để nhập vào database mới:

```bash
psql -h 127.0.0.1 -p 5432 -U postgres -d postgres -c "CREATE DATABASE engpro;"
psql -h 127.0.0.1 -p 5432 -U postgres -d engpro -v ON_ERROR_STOP=1 -f db/engpro-demo.sql
```

Điền `.env` bằng `PGPORT=5432`, mật khẩu PostgreSQL đã cài và tên database vừa tạo. Bản dump được xuất bằng `pg_dump 16.14`; dùng bộ PostgreSQL/`psql` 16 đã cập nhật, tương thích bản dump. Phương án Docker ở trên giúp dùng cùng dòng PostgreSQL 16.

### Khi khóa học có hiện nhưng video hoặc tài liệu chưa mở được

| Hiện tượng | Cách kiểm tra |
|---|---|
| Chỉ có dữ liệu mẫu ban đầu, thiếu nội dung bàn giao | Kiểm tra đã nhập `db/engpro-demo.sql` vào đúng database; dùng lệnh đếm ở bước 3. Khởi động lại máy chủ sau khi sửa `.env` |
| Đã sửa `PGDATABASE` nhưng website vẫn dùng dữ liệu cũ | Kiểm tra `DATABASE_URL` trong cấu hình và môi trường đang chạy; biến này được ưu tiên hơn nhóm `PG*` |
| Báo chưa đăng nhập hoặc không có quyền (`401`/`403`) | Quản trị viên xem từ **Quản lý khóa học**; học viên cần đăng ký đã được kích hoạt. Tài khoản giảng viên chỉ xem khóa của mình |
| Bài giảng có tên nhưng phát video/tải tệp báo không tìm thấy | Kiểm tra đã tải đủ `uploads/videos/`, `uploads/materials/`; tên và vị trí tệp phải khớp bản backup |
| Bài tiếp theo bị khóa | Hoàn thành điều kiện của bài trước và bài kiểm tra; không cần nhập lại database |
| Import báo bảng đã tồn tại hoặc trùng khóa | Database đã có dữ liệu; khôi phục sang database mới như hướng dẫn trên, không nhập chồng bản backup |
| Import báo không hiểu `\restrict` hoặc `\unrestrict` | Công cụ `psql` quá cũ so với dump. Dùng bản 16 đã cập nhật, từ 16.14; với máy cài mới bằng Docker, chạy `docker pull postgres:16` trước khi tạo container |
| Cổng `5433` đang được sử dụng | Khi tạo container mới, đổi phần ánh xạ thành `-p 127.0.0.1:5434:5432`, rồi dùng `PGPORT=5434` trong `.env` |
| `npm start` báo không hỗ trợ tùy chọn đọc `.env` | Kiểm tra `node -v` và dùng phiên bản Node.js đúng mục Công nghệ, sau đó chạy lại `npm ci` |

### Phương án khởi tạo database sạch

Mục này chỉ dành cho việc tự tạo nội dung từ đầu; người muốn xem nguyên các khóa học, video và tài liệu bàn giao dừng ở phần cài đặt đầy đủ phía trên. Tạo database trống rồi nhập `db/engpro.sql` thay cho `db/engpro-demo.sql`. Tệp này có cấu trúc và dữ liệu mẫu ban đầu, được dùng để nâng cấp cấu trúc database cũ; nó không chứa đầy đủ khóa học và hoạt động trong bản backup.

Sau khi khởi tạo sạch và cấu hình `.env`, có thể tạo thêm 5 khóa học IELTS, TOEIC, TOEFL, mỗi khóa 3 bài giảng kèm video, tài liệu và bài kiểm tra, cùng 6 đề test thử và luyện đề. Tất cả bài giảng dùng chung một video và một tài liệu do bạn chọn. Script không tạo tài khoản nào: khóa học đứng tên các giảng viên có sẵn (khóa IELTS mặc định là `hoang@gmail.com`, đổi bằng `--ielts-teacher`; khóa TOEIC, TOEFL chọn bằng `--teacher`), số học viên và đánh giá đều là của người dùng thật.

```bash
npm run demo -- --video duong-dan/video.mp4 --doc duong-dan/tai-lieu.docx --teacher email-giang-vien@gmail.com
```

Xóa toàn bộ dữ liệu demo, kể cả file đã chép vào `uploads/`:

```bash
npm run demo -- --remove
```

## Cập nhật dữ liệu bàn giao khi có khóa học hoặc học liệu mới

Phần này dành cho nhóm phát triển trên máy đang có dữ liệu gốc, không phải bước cài đặt của người nhận. Khi thêm khóa học, bài giảng, video hoặc tài liệu, cần xuất lại database và đưa cả tệp mới trong `uploads/` lên GitHub. Chỉ cập nhật mã nguồn hoặc chỉ chép thêm video sẽ chưa đủ để máy khác hiện được nội dung mới.

Với PostgreSQL trong container `engpro-postgres`, database `engpro`, chạy trong thư mục dự án trên macOS/Linux:

```bash
docker exec engpro-postgres pg_dump -U postgres -d engpro --no-owner --no-privileges --exclude-table-data=public.user_sessions --exclude-table-data=public.email_codes > db/engpro-demo.sql.tmp && mv db/engpro-demo.sql.tmp db/engpro-demo.sql
```

Lệnh ghi vào tệp tạm và chỉ thay bản backup cũ khi `pg_dump` thành công. Hai bảng phiên đăng nhập và mã xác nhận vẫn có cấu trúc trong bản sao lưu, nhưng không mang dữ liệu phiên/mã đang dùng sang máy khác. Nếu database gốc có tên khác, sửa đối số `-d` trước khi chạy.

Sau khi xuất thành công, commit cùng lúc `db/engpro-demo.sql`, các tệp học liệu trong `uploads/`, README và các thay đổi mã nguồn liên quan. Giữ `.env` và `node_modules/` trong `.gitignore`. Nếu đổi tài khoản thử hoặc mật khẩu rồi xuất backup mới, cập nhật lại mục tài khoản ở trên cho khớp.

## Ngôn ngữ giao diện

Website có tiếng Việt và tiếng Anh. Người dùng đổi ở chân trang hoặc trong Cài đặt tài khoản; lựa chọn được lưu trên trình duyệt và vào tài khoản (cột `users.ui_language`). Ngôn ngữ trợ lý AI trả lời là cài đặt riêng (`users.ai_language`), mặc định là tiếng Anh, tắt được trong Cài đặt tài khoản. Các trang viết bằng tiếng Việt, `js/i18n.js` thay chữ bằng bản dịch trong `js/i18n-en.js` ngay khi trang hiện ra. Muốn tìm chữ chưa dịch trên một trang: bật English rồi gõ `EngProI18n.missing()` trong Console của trình duyệt. Bảng điều khiển giảng viên và quản trị viên hiện vẫn chỉ có tiếng Việt.

## Kiểm thử

Thư mục `tests/` chứa các bộ kiểm thử API. Chúng chạy trên một PostgreSQL riêng bị xóa sạch mỗi lần, không đụng tới dữ liệu thật:

Runner `tests/run-suite.sh` cần zsh, Docker, curl, lsof và pkill. Chạy trên macOS hoặc Linux/WSL có các công cụ này; không chạy trực tiếp lệnh shell này trong PowerShell.

```bash
docker run -d --name engpro-pg-test -e POSTGRES_PASSWORD=testpass -e POSTGRES_DB=engpro -p 127.0.0.1:55432:5432 postgres:16
```

```bash
tests/run-suite.sh e2e-contact.js
```

## Cấu trúc thư mục

```
server.js        Máy chủ Express, toàn bộ API
db.js            Kết nối PostgreSQL
ai.js            Gọi Gemini: đổi model dự phòng khi quá tải, hàng đợi, xoay vòng khóa
mailer.js        Các mẫu email
vnpay.js         Tạo và kiểm tra liên kết thanh toán VNPay
data/            Ngân hàng câu hỏi test xếp loại
db/engpro.sql    Cấu trúc cơ sở dữ liệu và dữ liệu mẫu
db/engpro-demo.sql Bản backup đầy đủ để khôi phục dữ liệu bàn giao vào database trống
index.html       Trang chủ
pages/           Các trang giao diện
js/              Mã JavaScript dùng chung cho nhiều trang, gồm cả bộ chuyển ngôn ngữ i18n.js và từ điển i18n-en.js
scripts/         Script tạo và xóa dữ liệu demo
tests/           Các bộ kiểm thử API
uploads/         Video, tài liệu, ảnh đại diện và tệp tải lên đi kèm bản bàn giao
```

## Bảo mật

- Mật khẩu băm bằng bcrypt, có xác thực hai lớp, giới hạn đăng nhập sai và đá phiên khi đổi mật khẩu.
- Trong ứng dụng, video, tài liệu và CV được tải qua API có kiểm tra quyền. Cơ chế này không giới hạn truy cập bản sao tệp đã chia sẻ trong repository công khai.
- Mọi nội dung người dùng nhập đều được thoát ký tự trước khi hiển thị để chống chèn mã.
- Nội dung AI trả về được máy chủ kiểm tra lại từng trường trước khi lưu và hiển thị.
- Tệp `.env` chứa khóa bí mật đã nằm trong `.gitignore`, không đưa lên GitHub.
