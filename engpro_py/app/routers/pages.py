"""Trang HTML dựng ở máy chủ. URL giữ như bản cũ (/pages/x.html) vì thông báo, email và các trang khác đều trỏ tới đó.

Trang chưa chuyển sang Jinja2 vẫn do StaticFiles("/pages") trong main.py phục vụ.
"""
import sys
from urllib.parse import quote

from fastapi import APIRouter, Request
from fastapi.responses import RedirectResponse

from .. import ai, security, views, vnpay
from ..http import HTTPError
from ..templating import current_user, render
from .account import profile_data
from .admin import admin_tests_data
from .gv import feedback_data, gv_lecture_count, gv_stats_data
from .learning import enrollments_data, learn_data, test_info
from .payments import find_payment
from .public import course_data, courses_data, home_data, parse_stars, reviews_data
from .results import learning_data, placement_data, result_data, results_data
from .writing import is_id, my_writing_data, prompt_data, prompts_data, writing_submission_view

router = APIRouter(include_in_schema=False)
GET = ["GET", "HEAD"]


def _simple_page(name: str) -> None:
    """Trang không cần dữ liệu riêng ngoài người đang đăng nhập."""
    async def page(request: Request):
        return await render(request, f"pages/{name}.html")
    router.add_api_route(f"/pages/{name}.html", page, methods=GET, name=f"page-{name}")


for _name in ("help", "contact", "login", "register", "forgot-password"):
    _simple_page(_name)


@router.api_route("/", methods=GET)
@router.api_route("/index.html", methods=GET)
async def home(request: Request):
    try:
        data = await home_data()
    except Exception as e:  # noqa: BLE001  CSDL trục trặc thì trang chủ vẫn mở được, chỉ thiếu số liệu
        print("Không lấy được số liệu trang chủ:", e, file=sys.stderr, flush=True)
        data = {"stats": None, "reviews": []}
    return await render(request, "pages/home.html", **data)


@router.api_route("/pages/payment-result.html", methods=GET)
async def payment_result(request: Request, ref: str = "", error: str = ""):
    user = await current_user(request)
    payment = None
    if error == "signature":
        state = "bad_signature"
    elif not user:
        state = "login"
    else:
        payment = await find_payment(ref, user["id"])
        state = "not_found" if not payment else payment["status"] if payment["status"] in ("paid", "failed") else "pending"
    return await render(request, "pages/payment-result.html", user=user, state=state, ref=ref, payment=payment)


# ── Trang học viên ───────────────────────────────────────────
def _to_login(request: Request) -> RedirectResponse:
    """Chưa đăng nhập: sang trang đăng nhập rồi quay lại đúng trang này (login.js đọc ?next)."""
    here = request.url.path.rsplit("/", 1)[-1] + (f"?{request.url.query}" if request.url.query else "")
    return RedirectResponse("/pages/login.html?next=" + quote(here, safe=""), 302)


@router.api_route("/pages/courses.html", methods=GET)
async def courses(request: Request, type: str = "all"):
    user = await current_user(request)
    kind = type.lower() if type.lower() in ("ielts", "toefl", "toeic") else "all"
    return await render(request, "pages/courses.html", user=user, active="courses", filter=kind,
                        courses=await courses_data(user["id"] if user else None))


@router.api_route("/pages/course-detail.html", methods=GET)
async def course_detail(request: Request, id: str = "", rating: str = "", shown: str = ""):
    """?rating= và ?shown= do course-detail.js gửi khi lọc theo sao hoặc bấm "Xem thêm đánh giá"."""
    user = await current_user(request)
    data = await course_data(user, id)
    if not data:
        return await render(request, "pages/course-not-found.html", user=user, active="courses", status_code=404)
    stars = parse_stars(rating)
    limit = min(1000, max(8, int(shown))) if shown.isascii() and shown.isdigit() and len(shown) < 6 else 8
    return await render(request, "pages/course-detail.html", user=user, active="courses", stars_filter=stars,
                        reviews=await reviews_data(user, id, 1, limit, stars), **views.course_view(data))


@router.api_route("/pages/my-learning.html", methods=GET)
async def my_learning(request: Request):
    user = await current_user(request)
    if not user:
        return _to_login(request)
    view = views.learning_view(await learning_data(user["id"])) if user["role"] == "user" else {}
    return await render(request, "pages/my-learning.html", user=user, active="my-learning", **view)


@router.api_route("/pages/purchases.html", methods=GET)
async def purchases(request: Request):
    user = await current_user(request)
    if not user:
        return _to_login(request)
    return await render(request, "pages/purchases.html", user=user, vnpay_enabled=vnpay.is_configured(),
                        **views.purchases_view(await enrollments_data(user["id"]), user["email"]))


@router.api_route("/pages/results.html", methods=GET)
async def results(request: Request):
    user = await current_user(request)
    if not user:
        return _to_login(request)
    view = views.results_view(await results_data(user["id"]), await placement_data(user["id"])) if user["role"] == "user" else {}
    return await render(request, "pages/results.html", user=user, **view)


@router.api_route("/pages/profile.html", methods=GET)
async def profile(request: Request):
    user = await current_user(request)
    if not user:
        return _to_login(request)
    if user["role"] != "user":  # giảng viên, admin có phần hồ sơ riêng trong bảng điều khiển
        return RedirectResponse(f"/pages/dashboard-{user['role']}.html", 302)
    return await render(request, "pages/profile.html", user=user, p=await profile_data(user["id"]))


# ── Học bài ──────────────────────────────────────────────────
@router.api_route("/pages/course-learn.html", methods=GET)
async def course_learn(request: Request, id: str = ""):
    user = await current_user(request)
    if not user:
        return _to_login(request)
    if not is_id(id):
        return RedirectResponse("/pages/courses.html", 302)
    try:
        data = await learn_data(user, id)
    except HTTPError:  # chưa đăng ký hoặc chưa được duyệt
        return RedirectResponse("/pages/courses.html", 302)
    return await render(request, "pages/course-learn.html", user=user,
                        **views.learn_view(data, await feedback_data(user["id"], id), ai.is_configured()))


# ── Đề thi ───────────────────────────────────────────────────
async def _test_list(request: Request, name: str, type: str, exam: str):
    user = await current_user(request)
    return await render(request, f"pages/{name}.html", user=user, active=name, **views.tests_view(await admin_tests_data(user, type), exam.upper()))


@router.api_route("/pages/mock-test.html", methods=GET)
async def mock_test(request: Request, exam: str = ""):
    return await _test_list(request, "mock-test", "test_thu", exam)


@router.api_route("/pages/practice.html", methods=GET)
async def practice(request: Request, exam: str = ""):
    return await _test_list(request, "practice", "luyen_de", exam)


@router.api_route("/pages/placement-test.html", methods=GET)
async def placement_test(request: Request):
    user = await current_user(request)
    done = await placement_data(user["id"]) if user and user["role"] == "user" else []
    return await render(request, "pages/placement-test.html", user=user, last=done[0] if done else None)


@router.api_route("/pages/test-take.html", methods=GET)
async def test_take(request: Request, source: str = "", id: str = "", result: str = ""):
    """Làm bài (?source=course|admin&id=) hoặc xem lại một lần đã nộp (?source=&result=)."""
    user = await current_user(request)
    ctx = {"user": user, "error": None, "intro": None, "page_title": "Làm bài – EngPro"}
    if source not in ("course", "admin") or not (id or result):
        ctx["error"] = {"title": "Thiếu tham số", "message": "URL không hợp lệ.", "back": "courses.html"}
        return await render(request, "pages/test-take.html", status_code=400, **ctx)
    if not user:
        return _to_login(request)
    data = {"source": source, "ai_enabled": ai.is_configured()}
    try:
        if result:
            if not is_id(result):
                raise HTTPError("Không tìm thấy lần làm bài này", 404)
            security.role_required(request, "user")
            data |= {"result": await result_data(user["id"], source, result), "result_id": int(result)}
            ctx["page_title"] = data["result"]["test"]["title"] + " – Xem lại bài làm"
        else:
            if not is_id(id):
                raise HTTPError("Không tìm thấy bài thi", 404)
            info = await test_info(source, id, request)
            ctx["intro"] = views.take_view(source, info)
            ctx["page_title"] = info["test"]["title"] + " – EngPro"
            data |= {"info": info, "back": ctx["intro"]["back"]}
    except HTTPError as e:
        ctx["error"] = ({"title": "Không xem lại được bài làm", "message": e.message, "back": "results.html"} if result
                        else views.take_error(source, e))
        return await render(request, "pages/test-take.html", status_code=e.status, **ctx)
    return await render(request, "pages/test-take.html", page_data=data, **ctx)


# ── Luyện viết ───────────────────────────────────────────────
@router.api_route("/pages/writing.html", methods=GET)
async def writing(request: Request):
    user = await current_user(request)
    mine = await my_writing_data(user["id"]) if user and user["role"] == "user" else []
    return await render(request, "pages/writing.html", user=user, active="writing", **views.writing_view(await prompts_data(user), mine))


@router.api_route("/pages/writing-task.html", methods=GET)
async def writing_task(request: Request, id: str = "", submission: str = ""):
    """Viết bài theo một đề (?id=) hoặc xem điểm một bài đã nộp (?submission=)."""
    user = await current_user(request)
    ctx = {"user": user, "active": "writing", "error": None, "submission": None, "history": [], "enabled": ai.is_configured()}
    if submission:
        if not user:
            return _to_login(request)
        if user["role"] != "user":
            return await render(request, "pages/writing-task.html", status_code=403,
                                **{**ctx, "error": "Đăng nhập bằng tài khoản học viên để xem bài viết."})
        found = await writing_submission_view(submission, user["id"]) if is_id(submission) else None
        if not found:
            return await render(request, "pages/writing-task.html", status_code=404, **{**ctx, "error": "Không tìm thấy bài viết"})
        prompt = {**found, "title": found["prompt_title"], "time_minutes": None, "criteria": None}
        return await render(request, "pages/writing-task.html", **{**ctx, "p": prompt, "submission": views.submission_view(found)})
    data = await prompt_data(user, id)
    if not data:
        return await render(request, "pages/writing-task.html", status_code=404, **{**ctx, "error": "Không tìm thấy đề"})
    return await render(request, "pages/writing-task.html", **{**ctx, "p": data["prompt"], "history": data["history"]})


# ── Bảng điều khiển ──────────────────────────────────────────
HOME = {"user": "/index.html", "gv": "/pages/dashboard-gv.html", "admin": "/pages/dashboard-admin.html"}


@router.api_route("/pages/dashboard-gv.html", methods=GET)
async def dashboard_gv(request: Request):
    user = await current_user(request)
    if not user:
        return _to_login(request)
    if user["role"] != "gv":
        return RedirectResponse(HOME[user["role"]], 302)
    overview = views.gv_overview(await gv_stats_data(user["id"]), await gv_lecture_count(user["id"]))
    return await render(request, "pages/dashboard-gv.html", user=user, ov=overview)


@router.api_route("/pages/dashboard-admin.html", methods=GET)
async def dashboard_admin(request: Request):
    user = await current_user(request)
    if not user:
        return _to_login(request)
    if user["role"] != "admin":
        return RedirectResponse(HOME[user["role"]], 302)
    return await render(request, "pages/dashboard-admin.html", user=user)
