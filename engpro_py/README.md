# EngPro – máy chủ Python

Máy chủ và giao diện EngPro viết bằng **FastAPI, psycopg 3 và Jinja2**, dùng CSDL PostgreSQL, `js/` và `uploads/` ở thư mục cha. Chuyển từ bản Node.js/Express; việc chuyển đã xong cả máy chủ lẫn giao diện. API phải giữ **giống hệt** bản Node: 264 ca kiểm thử E2E trong `../tests/` là thước đo.

## Chạy

Cần [uv](https://docs.astral.sh/uv/) và PostgreSQL (container `engpro-postgres` trên OrbStack/Docker).

```bash
cd engpro_py
uv sync
uv run python -m app --reload    # đọc ../.env, cổng theo PORT (mặc định 8080)
```

`python -m app` nạp `../.env` nếu có; biến đã đặt sẵn trong môi trường được ưu tiên hơn. Chạy bằng Docker: xem `../docker-compose.yml`.

## Kiểm thử

```bash
uv run pytest                                   # unit test Python
uv run pytest tests_ui                          # test giao diện trên trình duyệt; HEADED=1 để xem, test hỏng thì ảnh ở tests_ui/out
../tests/run-suite.sh e2e-core.js               # E2E với máy chủ Python; SERVER=node để chạy với bản Node
node ../tests/static-audit.js                   # lời gọi API của giao diện chưa có route Python
uv run python tools/route_map.py                # cập nhật bảng tiến độ docs/ROUTES.md
node tools/export_ai_prompts.js                 # chép lại prompt AI từ ../server.js khi sửa prompt ở bản Node
```

Kiểm thử AI dùng `AI_PROVIDER=mock` (`run-suite.sh` tự đặt), không gọi Google.

## Giao diện

- `app/templates/layouts/`: `base.html` (phần `<head>`), `site.html` (có thanh điều hướng, chân trang), `auth.html` (đăng nhập, đăng ký), `dashboard.html` (bảng điều khiển giảng viên và quản trị). Trang nằm ở `templates/pages/`, đăng ký trong `app/routers/pages.py`, URL giữ dạng `/pages/x.html`.
- Bảng điều khiển: mỗi mục trong menu là một file `templates/dashboard/{gv,admin}/<mục>.html`, hộp thoại nằm ở `modals/`, JavaScript ở `static/js/dashboard-{gv,admin}/<mục>.js`. Thêm mục mới thì khai báo trong `nav`, `sections` và `scripts` của `pages/dashboard-*.html` và `SECTION_LOADERS` trong `main.js`. Bảng dữ liệu trong các mục vẫn tải qua API.
- `render()` trong `app/templating.py` tự truyền `user`. Template tự escape; không dùng `|safe` với dữ liệu người dùng. Gõ sai tên biến sẽ báo lỗi ngay.
- Nội dung chỉ đọc dựng ở máy chủ: route lấy dữ liệu bằng các hàm `*_data()` dùng chung với API, `app/views.py` đổi sang dạng hiển thị. JavaScript chỉ lo phần tương tác, cần dữ liệu thì đọc từ thẻ `<script type="application/json">` do template nhúng bằng `|tojson` (cùng định dạng với API); sau khi lưu thì gọi `refreshParts([id...])` (`static/js/refresh-parts.js`) để nạp lại đúng khối vừa đổi.
- Trang mới cần dữ liệu mẫu trong `tools/page_samples.py`; pytest và `static-audit.js` dùng mẫu này để rà mọi trạng thái.
- File tĩnh luôn gọi qua `{{ asset('/static/...') }}` để có mã phiên bản theo nội dung. JS riêng của trang nằm ở `app/static/js/pages/`.
- Thêm hoặc đổi lớp Tailwind thì build lại CSS (không cần Node):

```bash
uv run python tools/build_css.py            # --watch: tự build khi sửa; --check: báo nếu app.css đã cũ
```

### Bản dịch tiếng Anh

- Template và JavaScript viết tiếng Việt. Thêm chữ mới thì thêm `msgid`/`msgstr` vào `app/locale/en/LC_MESSAGES/messages.po`; pytest báo lỗi nếu trang còn chữ chưa dịch (`uv run python tools/i18n_missing.py` để xem danh sách). Hai bảng điều khiển chỉ có tiếng Việt.
- `{0}` trong `msgid` khớp một con số, `{*0}` khớp đoạn chữ bất kỳ. `msgctxt "block"` dùng cho câu có thẻ con cần đổi trật tự từ: các đoạn chữ nối bằng ` | `.
- Tên người, bài viết, tin nhắn... đặt trong thẻ có `translate="no"` để giữ nguyên.
- `app/i18n.py` (máy chủ) và `static/js/i18n.js` (chữ do JavaScript thêm) phải khớp chữ theo cùng một cách; `tests_ui/test_language.py` so hai bên trên mọi trang.

## Quy ước

- Truy vấn viết như `db.js`: `await db.query("SELECT ... WHERE id=?", [id])`. Xem chú thích đầu [app/db.py](app/db.py).
- Route ghi **đủ đường dẫn** (`@router.get("/api/gv/courses/{id}")`), không dùng `prefix` của `APIRouter`. Danh sách route lấy từ chính ứng dụng qua `tools/list_routes.py` (static-audit và `route_map.py` dùng chung), nên route đăng ký bằng vòng lặp (`router.add_api_route`) vẫn được tính.
- Kiểm tra dữ liệu gửi lên giữ đúng cách ép kiểu của JS (`Number()`, `String()`, `||`): dùng [app/jsutil.py](app/jsutil.py) và `js_round` thay cho `round()` của Python.
- Mỗi nhóm trong [docs/ROUTES.md](docs/ROUTES.md) là một file trong `app/routers/`.
- Câu lệnh, schema và bảng tĩnh của trợ lý AI nằm ở `app/data/ai_prompts.json`, xuất nguyên văn từ `server.js` bản Node bằng `tools/export_ai_prompts.js`. Đừng sửa tay file JSON này khi bản Node vẫn còn dùng.
- Đọc file Excel dùng `python-calamine`, lấy giá trị thô của ô. SheetJS bên Node lấy chữ đã định dạng, nên ô ngày tháng hoặc phần trăm có thể hiện khác nhau; chữ, số và True/False giống hệt.

## Cấu trúc

```text
engpro_py/
├── app/
│   ├── main.py       # Khởi tạo FastAPI, header bảo mật, gzip, phục vụ giao diện
│   ├── config.py     # Đọc biến môi trường, SESSION_SECRET
│   ├── db.py         # Pool psycopg, cú pháp ? như db.js, transaction
│   ├── http.py       # ok()/err(), JSON giống JSON.stringify của Node
│   ├── jsutil.py     # Ép kiểu kiểu JS
│   ├── courses.py    # Kiểm tra dữ liệu khóa học, điều kiện gửi duyệt
│   ├── exams.py      # Nội dung đề, chấm bài, lượt làm bài giữ giờ ở server
│   ├── learning.py   # Hạn nộp theo tuần, tiến độ, đoạn video đã xem
│   ├── ai.py         # Gọi Gemini: đổi key/model dự phòng, chờ thử lại, hàng đợi, chế độ mock
│   ├── ai_support.py # Giới hạn lượt, ghi lượt dùng, ngôn ngữ trả lời, làm sạch kết quả AI
│   ├── materials.py  # Bóc chữ tài liệu .docx/.pdf/.txt cho trợ lý bài giảng
│   ├── question_import.py  # Đọc câu hỏi từ .xlsx/.xls/.csv
│   ├── vnpay.py      # Ký và kiểm tra chữ ký VNPay 2.1.0
│   ├── data/placement.json  # Đề xếp trình độ (xuất từ ../data/placement.js)
│   ├── data/ai_prompts.json # Prompt và schema AI (xuất từ ../server.js)
│   ├── templating.py # Jinja2, asset(), render()
│   ├── i18n.py       # Chọn ngôn ngữ, dịch trang sang tiếng Anh
│   ├── locale/       # Bản dịch gettext (messages.po)
│   ├── templates/    # layouts, partials, pages
│   ├── static/       # css/app.css (build sẵn), js/
│   └── routers/      # pages (HTML), auth, account, public, admin, gv, test_content, learning, results, ai, writing, payments, ...
├── tests/            # pytest
├── tests_ui/         # Test giao diện bằng Playwright
├── tailwind/         # Cấu hình và CSS nguồn của Tailwind
├── tools/            # demo.py (dữ liệu demo), build_css.py, i18n_missing.py, render_pages.py, route_map.py, list_routes.py, export_ai_prompts.js
└── docs/ROUTES.md    # Bảng 190 route và tiến độ chuyển
```
