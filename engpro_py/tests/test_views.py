"""Phần chuẩn bị dữ liệu cho trang (app/views.py)."""
import re
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

from app import views
from tools import page_samples

NOW = datetime(2026, 12, 15, 5, 0, tzinfo=timezone.utc)  # 12 giờ trưa giờ Việt Nam


@pytest.fixture(autouse=True)
def fixed_now(monkeypatch):
    monkeypatch.setattr(views, "now", lambda: NOW)


@pytest.mark.parametrize("delta, relative, color", [
    (timedelta(days=3, hours=5), "còn 3 ngày", "upcoming"), (timedelta(hours=47), "còn 1 ngày", "soon"),
    (timedelta(hours=5), "còn 5 giờ", "soon"), (timedelta(seconds=20), "còn 1 phút", "soon"),
    (timedelta(days=-2), "quá hạn 2 ngày", "overdue"),
])
def test_deadline(delta, relative, color):
    d = views.deadline(NOW + delta)
    assert d["relative"] == relative and d["colors"] == views.DEADLINE_COLORS[color]
    assert views.deadline(None) is None


@pytest.mark.parametrize("seconds, text", [(0, "0 phút"), (90, "2 phút"), (3600, "1 giờ"), (8100, "2 giờ 15 phút")])
def test_duration(seconds, text):
    assert views.duration(seconds) == text


@pytest.mark.parametrize("status, percent, lectures, tab", [
    ("active", 40, 2, "progress"), ("active", 100, 2, "completed"), ("active", 100, 0, "progress"),
    ("completed", 0, 2, "completed"), ("pending", 0, 2, "pending"), ("rejected", 0, 2, "pending"),
])
def test_course_tab(status, percent, lectures, tab):
    assert views.course_tab({"enroll_status": status, "progress_percent": percent, "lecture_count": lectures}) == tab


def test_learning_view_empty():
    view = views.learning_view(page_samples.EMPTY_LEARNING)
    assert view["active_tab"] == "progress" and view["greeting"] == "buổi trưa" and view["deadlines"] == []


def test_purchases_skip_free_courses_and_sum_by_status():
    rows = page_samples.enrollments() + [{**page_samples.enrollments()[0], "price": 0}]
    view = views.purchases_view(rows, "a@b.vn")
    assert len(view["payments"]) == 5
    assert (view["sum_paid"], view["sum_pending"]) == (1490000, 2 * 1490000)


def test_weakest_skill_needs_enough_answers():
    data, placement = page_samples.results()
    assert views.results_view(data, placement)["weakest"]["label"] == "Nghe"
    data["by_part"]["listening"] = {"answered": 4, "correct": 0}
    assert views.results_view(data, placement)["weakest"] is None
    assert len(views.results_view(data, placement)["latest"]) == 1


def test_bank_matches_enroll_dialog():
    """Hộp thoại đăng ký (JS) và trang Thanh toán (Python) phải đưa cùng tài khoản nhận tiền."""
    js = (Path(__file__).resolve().parents[2] / "js" / "payment-info.js").read_text(encoding="utf-8")
    assert dict(re.findall(r"(\w+): '([^']*)'", re.search(r"BANK = \{(.*?)\}", js).group(1))) == views.BANK
    assert views.transfer_note("a@b.vn", " IELTS  4.0 – 5.5 ") == "a@b.vn_IELTS4.0–5.5"
    assert views.qr_url(120000, "a@b.vn_K") == (
        "https://img.vietqr.io/image/VCB-1040615283-qr_only.jpg?amount=120000&addInfo=a%40b.vn_K&accountName=EngPro")


def test_tests_view_states():
    view = views.tests_view(page_samples.exam_tests(), "TOEFL")
    new, doing, done, spent = view["tests"]
    assert (view["exam"], view["shown"], view["exams"]) == ("TOEFL", 1, [("all", 4), ("IELTS", 1), ("TOEFL", 1), ("TOEIC", 1)])
    assert (new["left"], doing["left"], done["left"], spent["left"]) == (None, 2, None, 0)
    assert [t["exhausted"] for t in view["tests"]] == [False, False, False, True]
    assert doing["duration_text"] == "Không giới hạn giờ"
    assert views.tests_view(page_samples.exam_tests(viewer=False), "LA")["shown"] == 4


def test_score_text():
    assert [views.score_text(*a) for a in ((6, 9), (6.5, 9), (4, 5), (3.5, 5), (None, 9))] == ["6.0", "6.5", "4", "3.5", "–"]


def test_writing_history_mixes_unwritten_prompts():
    view = views.writing_view(page_samples.writing_prompts(), page_samples.my_writing())
    assert [p["id"] for p in view["prompts"]] == [1, 2] and view["exams"] == ["all", "IELTS", "TOEIC"]
    assert [r["id"] for r in view["history"]] == [None, 1, 2, 3, 4, 5, 6]


def test_essay_parts_marks_corrections_without_overlap():
    essay = "I goes to school and he go home"
    fixes = [{"original": x} for x in ("he go", "I goes to", "goes", "không có", "")]
    assert views.essay_parts(essay, fixes) == [("I goes to", 2), (" school and ", None), ("he go", 1), (" home", None)]
    assert "".join(text for text, _ in views.essay_parts(essay, fixes)) == essay
    assert views.essay_parts("", fixes) == []


def test_learn_view_locks_after_unpassed_test():
    rows = views.learn_view(page_samples.learn(), [], True)["lectures"]
    assert [(x["unlocked"], x["done"], x["remind"], x["new_week"]) for x in rows] == [
        (True, False, True, True), (False, False, True, False), (False, True, False, True)]
    rows = views.learn_view(page_samples.learn(passed=[11]), [], True)["lectures"]
    assert [(x["unlocked"], x["done"]) for x in rows] == [(True, True), (True, False), (False, True)]


@pytest.mark.parametrize("source, over, button, left", [
    ("course", {}, "Bắt đầu làm bài", None), ("course", {"used": 1}, "Làm lại", None), ("admin", {"used": 2, "limit": 2}, "Đã hết lượt làm bài", None),
    ("admin", {"open_left": 95}, "Làm tiếp", "01:35"), ("admin", {"open_left": 0}, "Nộp bài", "00:00"), ("admin", {"open_left": -1}, "Làm tiếp", None),
])
def test_take_view_button(source, over, button, left):
    view = views.take_view(source, page_samples.test_info(source=source, **over))
    assert (view["button"], view["left"]) == (button, left)
    assert view["back"] == ("course-learn.html?id=1&lecture=2" if source == "course" else "practice.html")
    assert view["shuffled"] == "thứ tự câu hỏi và thứ tự đáp án"
