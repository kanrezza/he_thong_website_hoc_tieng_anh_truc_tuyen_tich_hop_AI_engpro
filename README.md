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

Website học và luyện thi **IELTS, TOEFL, TOEIC** cho ba vai trò: học viên, giảng viên và quản trị viên. Học viên học theo lộ trình band điểm; trợ lý AI (Google Gemini) giải thích câu sai, chấm bài viết và trả lời câu hỏi trong bài giảng.

## Tính năng

- **Học viên:** đăng ký và thanh toán khóa học (chuyển khoản, VNPay), xem video theo tiến độ, làm bài có tính giờ và tự lưu, test xếp loại, luyện đề, xem lại kết quả theo kỹ năng.
- **Trợ lý AI:** giải thích câu sai, nhận xét quá trình học, chấm Writing, hỏi đáp trong bài giảng, soạn nháp câu hỏi cho giảng viên.
- **Giảng viên:** soạn khóa học, bài giảng, đề kiểm tra (nhập từ Excel), theo dõi và nhận xét học viên.
- **Quản trị viên:** duyệt khóa học và đăng ký, quản lý người dùng và đề chung, thống kê doanh thu và lượt dùng AI.
- **Tài khoản:** xác thực hai lớp, xác nhận email, giao diện tiếng Việt và tiếng Anh.

## Công nghệ

Python 3.13 · FastAPI · Jinja2 · PostgreSQL 16 (psycopg 3) · Tailwind CSS · JavaScript thuần · Google Gemini · VNPay sandbox · Docker

## Chạy nhanh

Cần **Git** và **Docker** đang chạy. Dữ liệu mẫu (khóa học, video, tài liệu, đề thi) được nạp tự động ở lần đầu.

```bash
git clone https://github.com/kanrezza/he_thong_website_hoc_tieng_anh_truc_tuyen_tich_hop_AI_engpro.git engpro
cd engpro
docker compose up --build
```

Mở <http://localhost:8080>. Cổng 8080 bận thì chạy `COMPOSE_PORT=8090 docker compose up`. Tắt bằng `Ctrl + C`; lệnh `docker compose down -v` **xóa** dữ liệu đã nhập để làm lại từ đầu.

AI, email và VNPay cần khóa riêng trong `.env` (mẫu: [`.env.example`](.env.example)); không có khóa thì các phần còn lại vẫn chạy.

## Tài khoản dùng thử

Mật khẩu chung: `123456`

| Vai trò | Email |
|---|---|
| Học viên | `danh@gmail.com` |
| Giảng viên | `hoang@gmail.com` |
| Quản trị viên | `admin@gmail.com` |

Xem nhanh toàn bộ nội dung: đăng nhập quản trị viên, vào **Quản lý khóa học → Xem nội dung**. Chi tiết: [xem và chấm nội dung](docs/CAI_DAT.md#xem-và-chấm-nội-dung).

## Kiểm thử

423 ca tự động: 141 đơn vị, 18 giao diện (Playwright) và 264 API. Cách chạy ở [tài liệu phát triển](docs/PHAT_TRIEN.md#kiểm-thử).

## Tài liệu

- [Cài đặt và cấu hình](docs/CAI_DAT.md): chạy trực tiếp bằng uv, biến môi trường, xử lý sự cố
- [Kiểm thử và phát triển](docs/PHAT_TRIEN.md): bộ test, cấu trúc thư mục, cập nhật dữ liệu, bảo mật, bản Node cũ
- [Máy chủ Python](engpro_py/README.md): quy ước viết mã và giao diện

---

<div align="center">

Đồ án liên ngành · Nhóm 6

</div>
