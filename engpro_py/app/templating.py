"""Dựng trang HTML bằng Jinja2."""
import hashlib
import os
from functools import lru_cache

from fastapi import Request
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates
from jinja2 import StrictUndefined

from . import config, db, i18n, session, views
from .http import dumps
from .learning import VN_TZ, js_round

APP_DIR = config.ROOT / "engpro_py" / "app"
STATIC_DIR = APP_DIR / "static"

templates = Jinja2Templates(directory=APP_DIR / "templates")
templates.env.undefined = StrictUndefined  # gõ sai tên biến trong template thì báo lỗi, không âm thầm ra chuỗi rỗng
templates.env.policies["json.dumps_function"] = lambda value, **_: dumps(value)  # |tojson ra cùng định dạng với API (ngày giờ, số)
templates.env.trim_blocks = templates.env.lstrip_blocks = True


@lru_cache(maxsize=256)
def _version(path: str, mtime: int) -> str:
    with open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()[:10]


def asset(url: str) -> str:
    """Thêm ?v=<mã nội dung> để trình duyệt tự tải lại khi file đổi, không phải sửa số phiên bản bằng tay."""
    path = STATIC_DIR / url.removeprefix("/static/") if url.startswith("/static/") else config.ROOT / url.lstrip("/")
    return f"{url}?v={_version(str(path), os.stat(path).st_mtime_ns)}"


def vnd(amount) -> str:
    return f"{int(amount):,}".replace(",", ".") + "đ"


def price(amount) -> str:
    return vnd(amount) if (amount or 0) > 0 else "Miễn phí"


def vn_time(dt, style: str = "datetime") -> str:
    """Ngày giờ theo giờ Việt Nam, viết như toLocaleString('vi-VN')."""
    d = dt.astimezone(VN_TZ)
    day = f"{d.day}/{d.month}/{d.year}"
    return {"datetime": f"{d:%H:%M %d/%m/%Y}", "date": f"{d:%d/%m/%Y}", "short_date": day, "short": f"{d:%H:%M %d/%m}", "full": f"{d:%H:%M:%S} {day}"}[style]


def course_json(course) -> dict:
    """Phần thông tin khóa học mà hộp thoại đăng ký (js/enroll.js) cần."""
    return {"id": course["id"], "title": course["title"], "price": float(course["price"] or 0), "category_type": course["category_type"]}


templates.env.globals.update(asset=asset, lang="vi", i18n_version=lambda: i18n.translator().client_version)
templates.env.filters.update(vnd=vnd, price=price, vn_time=vn_time, js_round=js_round, duration=views.duration, course_json=course_json,
                             score=views.score_text)


async def current_user(request: Request) -> dict | None:
    """Người đang đăng nhập, đọc từ CSDL để tên và ảnh luôn mới. Phiên không còn hợp lệ thì coi như khách."""
    sess = session.get(request)
    await session.validate_user(sess)
    if not sess.user:
        return None
    return await db.query_one("SELECT id, name, email, role, avatar, ui_language FROM users WHERE id=?", [sess.user["id"]])


async def render(request: Request, template: str, *, status_code: int = 200, **context):
    """Dựng template kèm `user`, dịch sang tiếng Anh nếu người dùng chọn. `active` là mục được tô đậm trên thanh điều hướng."""
    context.setdefault("user", await current_user(request))
    context.setdefault("active", "")
    # Hai bảng điều khiển chưa có bản dịch nên luôn là tiếng Việt
    context["lang"] = "vi" if template.startswith("pages/dashboard-") else i18n.pick_lang(request.cookies.get(i18n.COOKIE), context["user"])
    page = templates.get_template(template).render(request=request, **context)
    if context["lang"] == "en":
        page = i18n.translator().html(page)
    res = HTMLResponse(page, status_code=status_code)
    res.headers["Cache-Control"] = "private, no-cache"  # trang có tên người dùng: không cho bộ nhớ đệm chung giữ
    return res
