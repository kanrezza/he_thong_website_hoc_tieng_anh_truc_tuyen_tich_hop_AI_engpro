"""Trang Jinja2: dựng được ở mọi trạng thái, escape dữ liệu người dùng, và thứ tự route/static đúng. Không cần CSDL."""
import re

import pytest
from fastapi.testclient import TestClient

from app import main, templating, views
from app.http import HTTPError
from app.routers import pages
from tools import page_samples

HOSTILE = '<img src=x onerror="alert(1)">'
STUDENT = {"id": 7, "name": HOSTILE, "email": "hv@example.com", "role": "user", "avatar": None}
PAYMENT = {"txn_ref": "T1", "amount": 1490000, "status": "paid", "transaction_no": "99", "course_id": 5,
           "course_title": HOSTILE, "message": None}


@pytest.fixture
def client(monkeypatch):
    """Không mở CSDL (không chạy lifespan); `client.user` là người đang đăng nhập."""
    c = TestClient(main.app)
    c.user = None

    async def current_user(request):
        return c.user

    async def home_data():
        return {"stats": {"courses": 12, "practice_tests": 34},
                "reviews": [{"user_name": HOSTILE, "rating": 4, "course_id": 3, "course_title": "IELTS", "comment": HOSTILE}]}

    async def find_payment(ref, user_id):
        assert user_id == 7
        return c.payment if ref == "T1" else None

    c.payment = PAYMENT
    monkeypatch.setattr(templating, "current_user", current_user)
    monkeypatch.setattr(pages, "current_user", current_user)
    monkeypatch.setattr(pages, "home_data", home_data)
    monkeypatch.setattr(pages, "find_payment", find_payment)
    return c


@pytest.mark.parametrize("path", ["/", "/index.html", "/pages/help.html", "/pages/contact.html", "/pages/login.html",
                                  "/pages/register.html", "/pages/forgot-password.html", "/pages/payment-result.html"])
@pytest.mark.parametrize("user", [None, STUDENT])
def test_page_renders(client, path, user):
    client.user = user
    res = client.get(path)
    assert res.status_code == 200
    assert "cdn.tailwindcss.com" not in res.text and "/static/css/app.css?v=" in res.text
    assert HOSTILE not in res.text
    assert "private" in res.headers["cache-control"]
    assert client.head(path).status_code == 200


def test_header_follows_login_state(client):
    guest = client.get("/pages/help.html").text
    assert 'id="auth-guest" class="flex' in guest and 'id="auth-user" class="hidden' in guest and "data-my-learning" not in guest
    client.user = STUDENT
    student = client.get("/pages/help.html").text
    assert 'id="auth-guest" class="hidden' in student and 'id="auth-user" class="flex' in student and "data-my-learning" in student
    client.user = {**STUDENT, "role": "gv", "avatar": "uploads/avatars/a.jpg"}
    teacher = client.get("/pages/help.html").text
    assert "data-my-learning" not in teacher and 'src="/uploads/avatars/a.jpg"' in teacher


def test_home_survives_database_error(client, monkeypatch):
    assert ">12<" in client.get("/").text

    async def broken():
        raise RuntimeError("mất kết nối")
    monkeypatch.setattr(pages, "home_data", broken)
    res = client.get("/")
    assert res.status_code == 200 and 'id="home-courses">–<' in res.text and "home-reviews" not in res.text


@pytest.mark.parametrize("query, user, payment, state", [
    ("?error=signature", None, PAYMENT, "bad_signature"),
    ("?ref=T1", None, PAYMENT, "login"),
    ("?ref=T1", STUDENT, PAYMENT, "paid"),
    ("?ref=T1", STUDENT, {**PAYMENT, "status": "failed"}, "failed"),
    ("?ref=T1", STUDENT, {**PAYMENT, "status": "pending"}, "pending"),
    ("?ref=khac", STUDENT, PAYMENT, "not_found"),
    ("", STUDENT, PAYMENT, "not_found"),
])
def test_payment_result_states(client, query, user, payment, state):
    client.user, client.payment = user, payment
    html = client.get("/pages/payment-result.html" + query).text
    assert f'data-state="{state}"' in html
    if state in ("paid", "failed", "pending"):
        assert "1.490.000đ" in html


def test_payment_ref_is_encoded_in_login_link(client):
    html = client.get("/pages/payment-result.html", params={"ref": '"><script>x'}).text
    assert "<script>x" not in html
    assert "/pages/login.html?next=payment-result.html%3Fref%3D%22%3E%3Cscript%3Ex" in html


def test_unknown_paths_return_404(client):
    assert client.get("/pages/khong-co.html").status_code == 404
    assert client.get("/static/../main.py").status_code == 404


@pytest.mark.parametrize("name", page_samples.variants())
def test_samples_render_escaped(name):
    """Mọi trạng thái của trang dựng được và không chèn thẳng chữ người dùng nhập vào HTML."""
    template = templating.templates.get_template(f"pages/{name}.html")
    for ctx in page_samples.variants(HOSTILE)[name]:
        html = template.render({"active": "", "user": None, **ctx})
        assert "<img src=x" not in html
        assert "Undefined" not in html


@pytest.mark.parametrize("page", ["my-learning", "purchases", "results", "profile", "course-learn", "dashboard-gv", "dashboard-admin"])
def test_private_pages_send_guest_to_login(client, page):
    res = client.get(f"/pages/{page}.html?a=1&b=2", follow_redirects=False)
    assert res.status_code == 302
    assert res.headers["location"] == f"/pages/login.html?next={page}.html%3Fa%3D1%26b%3D2"


def test_profile_redirects_staff_to_dashboard(client):
    for role in ("gv", "admin"):
        client.user = {**STUDENT, "role": role}
        res = client.get("/pages/profile.html", follow_redirects=False)
        assert (res.status_code, res.headers["location"]) == (302, f"/pages/dashboard-{role}.html")


@pytest.mark.parametrize("page, role, home", [
    ("dashboard-gv", "user", "/index.html"), ("dashboard-admin", "user", "/index.html"),
    ("dashboard-gv", "admin", "/pages/dashboard-admin.html"), ("dashboard-admin", "gv", "/pages/dashboard-gv.html")])
def test_dashboards_reject_other_roles(client, page, role, home):
    client.user = {**STUDENT, "role": role}
    res = client.get(f"/pages/{page}.html", follow_redirects=False)
    assert (res.status_code, res.headers["location"]) == (302, home)


@pytest.mark.parametrize("role", ["gv", "admin"])
def test_dashboard_menu_matches_sections(client, monkeypatch, role):
    """Mỗi mục trong menu có đúng một thẻ nội dung, và chỉ mục Tổng quan mở sẵn."""
    async def stats(user_id):
        return page_samples.gv_stats(HOSTILE)

    async def lectures(user_id):
        return 4
    monkeypatch.setattr(pages, "gv_stats_data", stats)
    monkeypatch.setattr(pages, "gv_lecture_count", lectures)
    client.user = {**STUDENT, "role": role}
    html = client.get(f"/pages/dashboard-{role}.html").text
    nav = re.findall(r'id="nav-([a-z-]+)" onclick="showSection', html)
    sections = re.findall(r'id="section-([a-z-]+)" data-title="[^"]+"', html)
    assert len(nav) >= 9 and len(set(sections)) == len(sections)
    assert set(sections) - set(nav) == ({"course-edit"} if role == "gv" else set()) and set(nav) <= set(sections)
    assert html.count('class="section active"') == 1 and html.count('aria-current="page"') == 1
    assert HOSTILE not in html


def test_gv_overview_numbers():
    view = views.gv_overview(page_samples.gv_stats(), 4)
    assert (view["students"], view["courses"], view["lectures"], view["progress"]) == (3, 2, 4, "17%")
    assert [c["width"] for c in view["per_course"]] == [100, 33]
    assert views.gv_overview({"total_students": 0, "total_courses": 0, "per_course": []}, 0)["progress"] == "—"


def test_course_detail_route(client, monkeypatch):
    seen = []

    async def course_data(viewer, course_id):
        return page_samples.course_detail() if course_id == "1" else None

    async def reviews_data(viewer, course_id, page, limit, stars):
        seen.append((limit, stars))
        return page_samples.reviews()
    monkeypatch.setattr(pages, "course_data", course_data)
    monkeypatch.setattr(pages, "reviews_data", reviews_data)
    for query in ("", "&rating=4&shown=16", "&rating=9&shown=-5", "&shown=99999999"):
        assert client.get(f"/pages/course-detail.html?id=1{query}").status_code == 200
    assert seen == [(8, None), (16, 4), (8, None), (8, None)]
    missing = client.get("/pages/course-detail.html?id=abc")
    assert missing.status_code == 404 and "Không tìm thấy khóa học" in missing.text


def test_courses_initial_filter(client, monkeypatch):
    async def courses_data(user_id, type=None):
        return page_samples.courses()
    monkeypatch.setattr(pages, "courses_data", courses_data)

    def hidden(query):
        html = client.get("/pages/courses.html" + query).text
        return html.count("flex flex-col hidden"), html.count('class="course-card')
    assert hidden("") == (0, 5)
    assert hidden("?type=TOEIC") == (4, 5)
    assert hidden("?type=la") == (0, 5)


def test_test_lists_filter_and_guest_links(client, monkeypatch):
    async def admin_tests_data(user, type):
        return page_samples.exam_tests(type, viewer=bool(user))
    monkeypatch.setattr(pages, "admin_tests_data", admin_tests_data)
    html = client.get("/pages/mock-test.html?exam=toefl").text
    assert html.count("login.html?next=mock-test.html") == 4 and "test-take.html?source=admin" not in html
    assert html.count("flex-col hidden") == 3
    client.user = STUDENT
    html = client.get("/pages/practice.html").text
    assert "Hiển thị 4 / 4 bộ đề" in html and "Đã dùng hết lượt" in html and "Làm tiếp" in html
    assert "flex-col hidden" not in html
    assert "Hiển thị 1 / 4 bộ đề" in client.get("/pages/practice.html?exam=TOEIC").text


def test_course_learn_route(client, monkeypatch):
    client.user = STUDENT

    async def learn_data(user, course_id):
        if course_id != "1":
            raise HTTPError("Bạn chưa đăng ký khóa học này", 403)
        return page_samples.learn(HOSTILE)

    async def feedback_data(user_id, course_id):
        return []
    monkeypatch.setattr(pages, "learn_data", learn_data)
    monkeypatch.setattr(pages, "feedback_data", feedback_data)
    res = client.get("/pages/course-learn.html?id=1")
    assert res.status_code == 200 and HOSTILE not in res.text
    for bad in ("2", "", "abc"):
        res = client.get(f"/pages/course-learn.html?id={bad}", follow_redirects=False)
        assert (res.status_code, res.headers["location"]) == (302, "/pages/courses.html")


def test_test_take_route(client, monkeypatch):
    async def test_info(source, id, request):
        if id == "5":
            raise HTTPError("Xem đủ video đã", 409, {"course_id": 8})
        return page_samples.test_info(source=source)
    monkeypatch.setattr(pages, "test_info", test_info)
    assert client.get("/pages/test-take.html?source=khac&id=1").status_code == 400
    res = client.get("/pages/test-take.html?source=course&id=1", follow_redirects=False)
    assert res.status_code == 302 and "next=test-take.html%3Fsource%3Dcourse%26id%3D1" in res.headers["location"]
    client.user = STUDENT
    assert 'id="btn-start"' in client.get("/pages/test-take.html?source=course&id=1").text
    gate = client.get("/pages/test-take.html?source=course&id=5")
    assert gate.status_code == 409 and "course-learn.html?id=8" in gate.text and "take-data" not in gate.text
    assert client.get("/pages/test-take.html?source=admin&id=abc").status_code == 404
    review = client.get("/pages/test-take.html?source=admin&result=abc")
    assert review.status_code == 404 and "/pages/results.html" in review.text


def test_writing_task_route(client, monkeypatch):
    async def prompt_data(user, id):
        return {"prompt": {**page_samples.writing_prompts()["prompts"][0], "criteria": ["Task Response"]}, "history": [], "enabled": True} if id == "1" else None

    async def submission_view(id, user_id):
        return page_samples.submission(status="grading") if id == "1" else None
    monkeypatch.setattr(pages, "prompt_data", prompt_data)
    monkeypatch.setattr(pages, "writing_submission_view", submission_view)
    assert 'id="essay"' in client.get("/pages/writing-task.html?id=1").text
    assert client.get("/pages/writing-task.html?id=2").status_code == 404
    assert client.get("/pages/writing-task.html?submission=1", follow_redirects=False).status_code == 302
    client.user = {**STUDENT, "role": "gv"}
    assert client.get("/pages/writing-task.html?submission=1").status_code == 403
    client.user = STUDENT
    html = client.get("/pages/writing-task.html?submission=1").text
    assert 'data-status="grading"' in html and 'id="essay"' not in html
    assert client.get("/pages/writing-task.html?submission=2").status_code == 404
