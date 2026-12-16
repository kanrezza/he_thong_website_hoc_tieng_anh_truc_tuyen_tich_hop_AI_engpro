"""Chuẩn bị cho test giao diện: CSDL riêng, máy chủ riêng và trình duyệt thật.

    uv run pytest tests_ui              # HEADED=1 để xem trình duyệt chạy

Cần container PostgreSQL thử nghiệm `engpro-pg-test` ở 127.0.0.1:55432 (cách tạo: ../tests/run-suite.sh).
Mỗi lần chạy xóa và tạo lại CSDL `engpro_ui`; không đụng tới CSDL thật hay CSDL của các bộ E2E.
"""
import os
import re
import socket
import subprocess
import sys
import time
from itertools import count
from pathlib import Path
from types import SimpleNamespace

import httpx
import psycopg
import pytest
from playwright.sync_api import Error, expect, sync_playwright

ROOT = Path(__file__).resolve().parent.parent
OUT = Path(__file__).resolve().parent / "out"
DB = {"host": "127.0.0.1", "port": 55432, "user": "postgres", "password": "testpass"}
DB_NAME = "engpro_ui"
PASSWORD = "matkhau123"
MATERIAL = "tai-lieu-test-ui.txt"
# Thay phông biểu tượng của Google: mỗi biểu tượng vẫn chiếm một ô vuông thay vì hiện tên dài của nó
ICON_CSS = ".material-symbols-outlined{display:inline-block;font-size:24px;line-height:1;width:1em;height:1em;overflow:hidden}"
expect.set_options(timeout=10_000)
_number = count(1)


@pytest.fixture(scope="session")
def base_url():
    try:
        with psycopg.connect(**DB, dbname="postgres", autocommit=True, connect_timeout=5) as conn:
            conn.execute(f"DROP DATABASE IF EXISTS {DB_NAME} WITH (FORCE)")
            conn.execute(f"CREATE DATABASE {DB_NAME}")
    except psycopg.OperationalError as e:
        pytest.exit(f"Chưa có PostgreSQL thử nghiệm, hãy chạy: docker start engpro-pg-test\n{e}", returncode=2)
    with psycopg.connect(**DB, dbname=DB_NAME, autocommit=True) as conn:
        conn.execute((ROOT.parent / "db" / "engpro.sql").read_text(encoding="utf-8"))

    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        port = s.getsockname()[1]
    url = f"http://127.0.0.1:{port}"
    # Bỏ cấu hình thật (email, VNPay, khóa AI) của người chạy; AI trả lời mẫu
    env = {k: v for k, v in os.environ.items()
           if not re.match(r"(PG|SMTP_|VNP_|AI_|GEMINI|GOOGLE_|DATABASE_URL|APP_|NODE_ENV|CONTACT_EMAIL|SESSION_SECRET)", k)}
    env |= {"PGHOST": DB["host"], "PGPORT": str(DB["port"]), "PGUSER": DB["user"], "PGPASSWORD": DB["password"],
            "PGDATABASE": DB_NAME, "AI_PROVIDER": "mock", "PYTHONUNBUFFERED": "1"}
    OUT.mkdir(exist_ok=True)
    for old in OUT.glob("*.png"):
        old.unlink()
    with open(OUT / "server.log", "w") as log:
        server = subprocess.Popen([sys.executable, "-m", "uvicorn", "app.main:app", "--host", "127.0.0.1", "--port", str(port)],
                                  cwd=ROOT, env=env, stdout=log, stderr=subprocess.STDOUT)
        try:
            for _ in range(100):
                if server.poll() is not None:
                    break
                try:
                    if httpx.get(url + "/api/health").is_success:
                        break
                except httpx.TransportError:
                    pass
                time.sleep(0.2)
            else:
                pytest.exit(f"Máy chủ không trả lời, xem {OUT / 'server.log'}", returncode=2)
            if server.poll() is not None:
                pytest.exit(f"Máy chủ không khởi động được, xem {OUT / 'server.log'}", returncode=2)
            yield url
        finally:
            server.terminate()
            server.wait(10)
            remove_uploads()


def remove_uploads():
    """Máy chủ thử lưu tài liệu vào uploads/ chung của dự án: xóa đúng những tệp test vừa tạo."""
    with psycopg.connect(**DB, dbname=DB_NAME) as conn:
        for (path,) in conn.execute("SELECT filepath FROM materials WHERE filename = %s", [MATERIAL]):
            (ROOT.parent / path).unlink(missing_ok=True)


@pytest.fixture(scope="session")
def browser():
    """Dùng Chrome có sẵn trên máy; không có thì dùng Chromium tải bằng `uv run playwright install chromium`."""
    options = {"headless": os.environ.get("HEADED") != "1"}
    with sync_playwright() as p:
        try:
            b = p.chromium.launch(channel="chrome", **options)
        except Error:
            b = p.chromium.launch(**options)
        yield b
        b.close()


# ── Dữ liệu dựng qua API ─────────────────────────────────────
class Api(httpx.Client):
    """Một người dùng gọi thẳng API để dựng dữ liệu cho test."""

    def call(self, method, url, body=None, **kwargs):
        res = self.request(method, url, json=body, **kwargs).json()
        assert res["success"], (method, url, res)
        return res.get("data")


def login(base_url, email, password="123456"):
    api = Api(base_url=base_url, timeout=20)
    api.call("POST", "/api/auth/login", {"email": email, "password": password})
    return api


@pytest.fixture(scope="session")
def admin(base_url):
    return login(base_url, "admin@gmail.com")


@pytest.fixture(scope="session")
def teacher(base_url):
    return login(base_url, "hoang@gmail.com")


@pytest.fixture(scope="session")
def category(admin):
    return next(c["id"] for c in admin.call("GET", "/api/admin/categories") if c["type"] == "IELTS")


@pytest.fixture(scope="session")
def make_course(teacher, admin, category):
    """Khóa đã duyệt: bài 1 có bài kiểm tra 2 câu (đạt 100%), bài 2 mở khóa sau khi đạt."""
    def make(price=500000, max_attempts=0):
        title = f"Khóa giao diện {next(_number)}"
        cid = teacher.call("POST", "/api/gv/courses", {
            "title": title, "category_id": category, "price": price, "level": "Cơ bản", "band_from": "4.0", "band_to": "5.0",
            "description": "Khóa học dùng để kiểm thử giao diện từ lúc đăng ký đến lúc xem kết quả.", "objectives": "Dùng đúng thì hiện tại đơn"})["id"]
        lectures = []
        for i, name in enumerate(("Bài 1: Hiện tại đơn", "Bài 2: Hiện tại tiếp diễn"), 1):
            lecture = teacher.call("POST", "/api/gv/lectures", {"course_id": cid, "title": name, "skill": "Grammar", "order_num": i, "week_number": 1})["id"]
            lectures.append(lecture)
            teacher.post("/api/gv/materials", data={"course_id": cid, "lecture_id": lecture},
                         files={"file": (MATERIAL, b"S + V(s/es)", "text/plain")}).raise_for_status()
        test = teacher.call("POST", "/api/gv/tests", {
            "course_id": cid, "lecture_id": lectures[0], "title": f"Kiểm tra {title}", "num_questions": 2, "duration_minutes": 10,
            "pass_percent": 100, "max_attempts": max_attempts})["id"]
        teacher.call("POST", f"/api/gv/tests/{test}/questions", {
            "question_type": "mcq", "question_text": "She ___ to school every day.", "option_a": "go", "option_b": "goes", "option_c": "going", "correct_answer": "B"})
        teacher.call("POST", f"/api/gv/tests/{test}/questions", {
            "question_type": "fill", "question_text": "He ___ (watch) TV.", "accepted_answers": ["watches"]})
        teacher.call("POST", f"/api/gv/courses/{cid}/submit")
        admin.call("PUT", f"/api/admin/courses/{cid}", {"action": "approve"})
        return SimpleNamespace(id=cid, title=title, test=test)
    return make


@pytest.fixture
def activate(admin):
    """Admin xác nhận học phí: kích hoạt đăng ký đang chờ của một khóa."""
    def run(course):
        enrollment = next(e for e in admin.call("GET", "/api/admin/enrollments") if e["course_id"] == course.id and e["status"] == "pending")
        admin.call("PUT", f"/api/admin/enrollments/{enrollment['id']}", {"action": "approve"})
    return run


@pytest.fixture
def account():
    n = next(_number)
    return SimpleNamespace(name=f"Học Viên {n}", email=f"hocvien{n}@example.com", password=PASSWORD)


@pytest.fixture
def student(base_url, account):
    """Học viên mới tạo, gọi được API."""
    form = {"name": account.name, "email": account.email, "password": account.password, "role": "user"}
    httpx.post(base_url + "/api/auth/register", files={k: (None, v) for k, v in form.items()}).raise_for_status()
    return login(base_url, account.email, account.password)


# ── Trang trình duyệt ────────────────────────────────────────
@pytest.hookimpl(wrapper=True)
def pytest_runtest_makereport(item, call):
    report = yield
    if report.when == "call":
        item.failed_in_call = report.failed
    return report


@pytest.fixture
def open_page(browser, base_url, request):
    """Mở trang trình duyệt mới, có thể kèm phiên của `api`. Test hỏng thì chụp màn hình vào tests_ui/out.

    Mọi trang đều phải sạch lỗi JavaScript và không có phản hồi 404 hay 5xx từ máy chủ EngPro.
    """
    contexts, pages, problems = [], [], []

    def make(api=None, width=1280, height=900):
        ctx = browser.new_context(base_url=base_url, viewport={"width": width, "height": height}, locale="vi-VN")
        contexts.append(ctx)
        # Không ra Internet (phông chữ, mã QR...) để kết quả không phụ thuộc mạng
        ctx.route(lambda url: not url.startswith((base_url, "data:", "blob:")), lambda route: route.abort())
        ctx.route(re.compile(r"^https://fonts\.googleapis\.com/"), lambda route: route.fulfill(content_type="text/css", body=ICON_CSS))
        if api:
            ctx.add_cookies([{"name": c.name, "value": c.value, "url": base_url} for c in api.cookies.jar])
        page = ctx.new_page()
        page.set_default_timeout(10_000)
        page.on("pageerror", lambda e: problems.append(f"lỗi JavaScript ở {page.url}: {e}"))
        page.on("response", lambda r: problems.append(f"{r.status} {r.request.method} {r.url}")
                if r.url.startswith(base_url) and (r.status == 404 or r.status >= 500) else None)
        pages.append(page)
        return page
    yield make
    if getattr(request.node, "failed_in_call", False) or problems:
        for i, page in enumerate(pages, 1):
            page.screenshot(path=OUT / f"{request.node.name}-{i}.png", full_page=True)
    for ctx in contexts:
        ctx.close()
    assert not problems, "\n".join(problems)


@pytest.fixture
def page(open_page):
    return open_page()
