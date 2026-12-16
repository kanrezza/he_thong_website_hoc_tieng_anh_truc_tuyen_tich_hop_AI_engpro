"""EngPro bản Python. Chạy: uv run python -m app [--reload] (xem app/__main__.py)."""
import asyncio
import sys
import traceback
from contextlib import asynccontextmanager, suppress

from fastapi import FastAPI, Request, Response
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.staticfiles import StaticFiles

from . import config, db, i18n, security, session
from .http import HTTPError, err, ok
from .templating import STATIC_DIR
from .exams import finalize_expired_attempts
from .routers import (account, admin, admin_enrollments, ai, auth, contact, gv, learning, notifications, pages, payments, public,
                      results, test_content, writing)


async def _every(seconds: int, job, label: str, first: int | None = None):
    await asyncio.sleep(seconds if first is None else first)
    while True:
        try:
            result = job()
            if asyncio.iscoroutine(result):
                await result
        except Exception as e:  # noqa: BLE001
            print(f"{label}: {e}", file=sys.stderr, flush=True)
        await asyncio.sleep(seconds)


async def check_database() -> None:
    """Báo khi CSDL chưa có bảng hoặc còn ở bản cũ (checkDatabase của server.js)."""
    row = await db.query_one(
        """SELECT to_regclass('public.users') IS NOT NULL AS ready,
                  EXISTS (SELECT 1 FROM information_schema.columns
                          WHERE table_name = 'enrollments' AND column_name = 'activated_at')
                  AND to_regclass('public.notifications') IS NOT NULL
                  AND EXISTS (SELECT 1 FROM information_schema.columns
                              WHERE table_name = 'users' AND column_name = 'totp_enabled')
                  AND to_regclass('public.test_attempts') IS NOT NULL
                  AND to_regclass('public.placement_results') IS NOT NULL
                  AND to_regclass('public.email_codes') IS NOT NULL
                  AND to_regclass('public.user_sessions') IS NOT NULL
                  AND to_regclass('public.course_reviews') IS NOT NULL
                  AND EXISTS (SELECT 1 FROM information_schema.columns
                              WHERE table_name = 'enrollments' AND column_name = 'price')
                  AND to_regclass('public.ai_usage') IS NOT NULL
                  AND to_regclass('public.writing_submissions') IS NOT NULL AS upgraded""")
    if not row["ready"]:
        print("⚠️  CSDL chưa có bảng. Hãy chạy file db/engpro.sql trước (xem hướng dẫn đầu file).", file=sys.stderr, flush=True)
    elif not row["upgraded"]:
        print("⚠️  CSDL đang ở bản cũ. Hãy chạy lại db/engpro.sql để cập nhật (dữ liệu cũ được giữ nguyên).", file=sys.stderr, flush=True)


@asynccontextmanager
async def lifespan(app: FastAPI):
    await db.open()
    try:
        await check_database()
    except Exception as e:  # noqa: BLE001
        print("⚠️  Không kết nối được PostgreSQL:", e, file=sys.stderr, flush=True)
    tasks = [
        asyncio.create_task(_every(10 * 60, security.prune_memory, "Không dọn được bộ đếm đăng nhập")),
        asyncio.create_task(_every(15 * 60, session.prune_expired, "Không dọn được phiên hết hạn")),
        asyncio.create_task(_every(60, finalize_expired_attempts, "Tự nộp bài hết giờ lỗi")),
        asyncio.create_task(_every(30 * 60, notifications.send_deadline_reminder_emails, "Quét email nhắc hạn lỗi", first=60)),
        asyncio.create_task(_every(10 * 60, writing.release_stuck_writing_submissions, "Không quét được bài viết bị kẹt", first=0)),
    ]
    print("✅  EngPro (Python) đã sẵn sàng", flush=True)
    yield
    for t in tasks:
        t.cancel()
        with suppress(asyncio.CancelledError):
            await t
    await db.close()


app = FastAPI(title="EngPro", lifespan=lifespan, docs_url=None, redoc_url=None, openapi_url=None)


@app.exception_handler(HTTPError)
async def http_error(request: Request, e: HTTPError):
    return err(e.message, e.status, e.data)


@app.exception_handler(Exception)
async def server_error(request: Request, e: Exception):
    traceback.print_exception(e, file=sys.stderr)
    return err("Lỗi hệ thống", 500)


@app.middleware("http")
async def session_middleware(request: Request, call_next):
    sess = await session.load(request)
    request.state.session = sess
    # Mỗi yêu cầu có đăng nhập: kiểm tra tài khoản vẫn hợp lệ (bị khóa, bị xóa, đổi vai trò, đăng xuất thiết bị khác)
    if request.url.path.startswith(("/api", "/uploads")):
        await session.validate_user(sess)
    response = await call_next(request)
    await session.save(request, response)
    return response


@app.middleware("http")
async def security_headers(request: Request, call_next):
    res = await call_next(request)
    # setdefault: route nào đã tự đặt (ví dụ xem PDF trong khung) thì giữ, giống Express ghi đè sau middleware
    res.headers["X-Content-Type-Options"] = "nosniff"
    res.headers.setdefault("X-Frame-Options", "DENY")
    res.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    res.headers.setdefault("Content-Security-Policy", "frame-ancestors 'none'; object-src 'none'; base-uri 'self'; form-action 'self'")
    if request.url.scheme == "https":
        res.headers["Strict-Transport-Security"] = "max-age=15552000; includeSubDomains"
    return res


app.add_middleware(GZipMiddleware, minimum_size=1024)

for module in (auth, account, contact, admin_enrollments, public, notifications, admin, gv, test_content, learning, results,
               payments, ai, writing, pages):
    app.include_router(module.router)


@app.get("/i18n/en.js")
async def i18n_en():
    """Bản dịch tiếng Anh cho static/js/i18n.js; địa chỉ kèm ?v= theo nội dung nên trình duyệt giữ lâu được."""
    return Response(i18n.translator().client_js, media_type="text/javascript", headers={"Cache-Control": "public, max-age=31536000, immutable"})


@app.get("/api/health")
async def health():
    row = await db.query_one("SELECT 1 AS ok")
    return ok({"db": bool(row and row["ok"] == 1)})


# Chỉ public thư mục giao diện, giống server.js (video, tài liệu, CV đi qua route có kiểm tra quyền)
app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")
app.mount("/js", StaticFiles(directory=config.ROOT / "js"), name="js")
app.mount("/uploads/avatars", StaticFiles(directory=config.ROOT / "uploads" / "avatars"), name="avatars")
