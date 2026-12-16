"""Chuẩn bị dữ liệu cho các trang Jinja2: hạn nộp, trạng thái khóa học, thống kê kết quả. Không đụng CSDL."""
from __future__ import annotations

from datetime import datetime, timedelta, timezone
from urllib.parse import quote

from .learning import VN_TZ, format_vn_datetime, js_round

HOUR = 3600


def now() -> datetime:
    return datetime.now(timezone.utc)


# ── Hạn nộp (cùng quy tắc với js/deadline.js) ────────────────
DEADLINE_COLORS = {
    "overdue": {"text": "text-error", "bg": "bg-red-50", "border": "border-red-200"},
    "soon": {"text": "text-amber-700", "bg": "bg-amber-50", "border": "border-amber-200"},
    "upcoming": {"text": "text-on-surface-variant", "bg": "bg-surface-low", "border": "border-outline-variant/40"},
}


def deadline(due_at: datetime | None) -> dict | None:
    """Hạn nộp dạng hiển thị: "Thứ 7, 26/09 lúc 21:00", "còn 3 ngày", màu theo mức gấp."""
    if not due_at:
        return None
    diff = (due_at - now()).total_seconds()
    left = abs(diff)
    if left >= 24 * HOUR:
        text = f"{int(left // (24 * HOUR))} ngày"
    elif left >= HOUR:
        text = f"{int(left // HOUR)} giờ"
    else:
        text = f"{max(1, int(left // 60))} phút"
    state = "overdue" if diff < 0 else "soon" if diff < 48 * HOUR else "upcoming"
    return {"text": format_vn_datetime(due_at), "relative": ("quá hạn " if diff < 0 else "còn ") + text, "state": state,
            "colors": DEADLINE_COLORS[state]}


# ── Học tập của tôi ──────────────────────────────────────────
def course_tab(c: dict) -> str:
    """Khóa nằm ở tab nào: progress | completed | pending."""
    if c["enroll_status"] not in ("active", "completed"):
        return "pending"
    finished = c["enroll_status"] == "completed" or (c["lecture_count"] > 0 and c["progress_percent"] == 100)
    return "completed" if finished else "progress"


def learning_view(data: dict) -> dict:
    courses = data["courses"]
    tabs = {key: [c for c in courses if course_tab(c) == key] for key in ("progress", "completed", "pending")}
    for c in courses:
        if c.get("next"):
            c["next"]["deadline"] = deadline(c["next"]["due_at"])
    # Quá hạn và trong 14 ngày tới, tối đa 5 mục (danh sách đã sắp theo hạn nên mục quá hạn đứng trước)
    limit = now() + timedelta(days=14)
    soon = [d for d in data["deadlines"] if d["due_at"] and d["due_at"] <= limit][:5]
    hour = now().astimezone(VN_TZ).hour
    return {
        "tabs": tabs,
        # Không có khóa đang học mà có khóa chờ kích hoạt thì mở sẵn tab đó
        "active_tab": "pending" if not tabs["progress"] and tabs["pending"] else "progress",
        "greeting": "buổi sáng" if hour < 11 else "buổi trưa" if hour < 14 else "buổi chiều" if hour < 18 else "buổi tối",
        "deadlines": [{**d, "deadline": deadline(d["due_at"])} for d in soon],
        "stats": data["activity"]["last28"],
        "calendar": {
            "today": data["activity"]["today"], "days": data["activity"]["days"],
            "due": sorted({f"{d['due_at'].astimezone(VN_TZ):%Y-%m-%d}" for d in data["deadlines"] if d["due_at"]}),
        },
    }


# ── Thanh toán ───────────────────────────────────────────────
# Cùng tài khoản nhận tiền với js/payment-info.js (hộp thoại đăng ký); tests/test_views.py kiểm tra hai nơi khớp nhau
BANK = {"code": "VCB", "name": "VCB (Vietcombank)", "account": "1040615283", "accountName": "EngPro"}


def transfer_note(email: str, course_title: str) -> str:
    """Nội dung chuyển khoản: email + tên khóa học viết liền, để admin đối chiếu khi xác nhận."""
    return (email or "user@mail.com") + "_" + "".join(str(course_title or "").split())


def qr_url(amount: int, note: str) -> str:
    return (f"https://img.vietqr.io/image/{BANK['code']}-{BANK['account']}-qr_only.jpg"
            f"?amount={amount}&addInfo={quote(note, safe="-_.!~*'()")}&accountName={BANK['accountName']}")


def purchases_view(enrollments: list, email: str) -> dict:
    paid = [dict(c) for c in enrollments if (c["price"] or 0) > 0]  # khóa miễn phí không có giao dịch thanh toán
    for c in paid:
        if c["enroll_status"] == "pending":
            c["note"] = transfer_note(email, c["title"])
            c["qr"] = qr_url(int(c["price"]), c["note"])

    def total(*statuses):
        return sum(c["price"] for c in paid if c["enroll_status"] in statuses)
    return {"payments": paid, "sum_paid": total("active", "completed"), "sum_pending": total("pending"), "bank": BANK}


# ── Kết quả học tập ──────────────────────────────────────────
PARTS = [("listening", "Nghe", "câu trong phần nghe"), ("reading", "Đọc", "câu trong bài đọc"),
         ("other", "Câu hỏi lẻ", "ngữ pháp, từ vựng…")]
TYPES = [("mcq", "Trắc nghiệm", ""), ("tfng", "True / False / Not Given", ""), ("fill", "Điền từ", "")]
TEST_FILTERS = [("all", "Tất cả"), ("course", "Kiểm tra khóa học"), ("test_thu", "Test thử"), ("luyen_de", "Luyện đề")]


def _bars(items, tally: dict) -> list[dict]:
    out = []
    for key, label, hint in items:
        t = tally.get(key) or {"answered": 0, "correct": 0}
        rate = js_round(t["correct"] / t["answered"] * 100) if t["answered"] else None
        out.append({**t, "label": label, "hint": hint, "rate": rate})
    return out


def results_view(data: dict, placement: list) -> dict:
    parts = _bars(PARTS, data["by_part"])
    # Kỹ năng cần ôn: tỉ lệ đúng thấp nhất (dưới 80%) trong các kỹ năng đã làm ít nhất 5 câu
    weak = [p for p in parts if p["rate"] is not None and p["answered"] >= 5 and p["rate"] < 80]
    attempts = data["attempts"]
    return {
        "summary": data["summary"], "parts": parts, "types": _bars(TYPES, data["by_type"]),
        "weakest": min(weak, key=lambda p: p["rate"]) if weak else None,
        "attempts": attempts,
        "filters": [(key, label, len(attempts) if key == "all" else sum(a["test_type"] == key for a in attempts))
                    for key, label in TEST_FILTERS],
        "placement": placement,
        # Lần gần nhất của mỗi kỳ thi (danh sách đã xếp mới nhất trước)
        "latest": [r for r in (next((p for p in placement if p["exam"] == e), None) for e in ("ielts", "toefl", "toeic")) if r],
    }


# ── Chi tiết khóa học ────────────────────────────────────────
WEEKDAYS = ["", "Thứ 2", "Thứ 3", "Thứ 4", "Thứ 5", "Thứ 6", "Thứ 7", "Chủ nhật"]


def duration(seconds) -> str:
    """"45 phút", "2 giờ", "2 giờ 15 phút"."""
    minutes = js_round((seconds or 0) / 60)
    if minutes < 60:
        return f"{minutes} phút"
    return f"{minutes // 60} giờ" + (f" {minutes % 60} phút" if minutes % 60 else "")


def lecture_seconds(lecture: dict) -> int:
    return lecture["video_duration"] or (lecture["duration_minutes"] or 0) * 60


def course_view(data: dict) -> dict:
    course, stats = data["course"], data["stats"]
    summary = next((line for line in (course["description"] or "").split("\n") if line.strip()), "")
    # Nhóm bài giảng theo tuần; bài chưa xếp tuần để cuối
    by_week: dict[int, list] = {}
    for lecture in data["lectures"]:
        by_week.setdefault(lecture["week_number"] or 0, []).append({**lecture, "seconds": lecture_seconds(lecture)})
    weeks = [{
        "title": f"Tuần {w}" if w else "Bài giảng bổ sung" if len(by_week) > 1 else "Danh sách bài giảng",
        "lectures": by_week[w], "seconds": sum(x["seconds"] for x in by_week[w]),
    } for w in sorted(by_week, key=lambda w: w or 999)]
    video = duration(stats["video_seconds"]) if stats["video_seconds"] else ""
    includes = [("play_circle", f"{stats['lecture_count']} bài giảng" + (f" · {video} video" if video else ""))]
    if stats["weeks"]:
        includes.append(("calendar_month", f"Lộ trình {stats['weeks']} tuần"))
    if stats["material_count"]:
        includes.append(("description", f"{stats['material_count']} tài liệu tải về"))
    if stats["test_count"]:
        includes.append(("quiz", f"{stats['test_count']} bài kiểm tra"))
    if course["due_weekday"]:
        includes.append(("event", f"Hạn nộp bài {WEEKDAYS[course['due_weekday']]} lúc {str(course['due_time'])[:5]} hằng tuần"))
    includes.append(("forum", "Hỏi đáp với giảng viên dưới mỗi bài giảng"))
    return {
        **data, "summary": summary[:217] + "..." if len(summary) > 220 else summary, "week_groups": weeks, "includes": includes,
        "curriculum_summary": " · ".join(filter(None, [
            f"{stats['weeks']} tuần" if stats["weeks"] else "", f"{stats['lecture_count']} bài giảng", f"{video} video" if video else ""])),
    }


# ── Test thử, luyện đề ───────────────────────────────────────
def tests_view(tests: list, exam: str) -> dict:
    """Thẻ đề thi. `exam` là kỳ thi đang lọc, viết hoa (không có đề nào thuộc kỳ thi đó thì hiện tất cả)."""
    rows = []
    for t in tests:
        used, limit = t.get("attempts_used") or 0, t["max_attempts"] or 0
        left = max(0, limit - used) if limit > 0 else None
        in_progress = bool(t.get("in_progress"))
        rows.append({**t, "exam": (t["category_type"] or "").upper(), "used": used, "left": left, "open": in_progress,
                     "exhausted": "attempts_used" in t and left == 0 and not in_progress,
                     "duration_text": f"{t['duration_minutes']} phút" if (t["duration_minutes"] or 0) > 0 else "Không giới hạn giờ"})
    count = {e: sum(t["exam"] == e for t in rows) for e in ("IELTS", "TOEFL", "TOEIC")}
    exam = exam if count.get(exam) else "all"
    return {"tests": rows, "exam": exam, "shown": count.get(exam, len(rows)),
            "exams": [("all", len(rows)), *((e, n) for e, n in count.items() if n)]}


# ── Luyện viết ───────────────────────────────────────────────
def score_text(value, scale_max) -> str:
    """Band IELTS luôn có một chữ số lẻ ("6.0"), thang khác thì bỏ số 0 thừa ("4")."""
    if value is None:
        return "–"
    return f"{float(value):.1f}" if float(scale_max) == 9 else f"{float(value):g}"


def writing_view(data: dict, submissions: list) -> dict:
    prompts = [p for p in data["prompts"] if not p["mine"]]
    # Bài viết theo đề tự tạo, và cả đề tự tạo chưa viết bài nào để quay lại viết hoặc xóa
    history = [{**s, "title": s["prompt_title"]} for s in submissions if s["mine"]]
    history += [{"id": None, "prompt_id": p["id"], "title": p["title"], "task_label": p["task_label"], "created_at": p["created_at"]}
                for p in data["prompts"] if p["mine"] and not p.get("my_latest_id")]
    return {"enabled": data["enabled"], "prompts": prompts, "history": sorted(history, key=lambda r: r["created_at"], reverse=True),
            "exams": ["all", *(e for e in ("IELTS", "TOEFL", "TOEIC") if any(p["exam"] == e for p in prompts))]}


def essay_parts(essay: str, corrections: list) -> list[tuple[str, int | None]]:
    """Cắt bài viết thành từng đoạn [(chữ, số thứ tự lỗi hoặc None)] để tô các chỗ AI sửa; lỗi chồng lên nhau thì giữ lỗi đầu."""
    ranges: list[tuple[int, int, int]] = []
    for n, c in enumerate(corrections, 1):
        start = essay.find(c["original"]) if c["original"] else -1
        end = start + len(c["original"])
        if start >= 0 and not any(start < e and end > s for s, e, _ in ranges):
            ranges.append((start, end, n))
    parts, at = [], 0
    for start, end, n in sorted(ranges):
        parts += [(essay[at:start], None), (essay[start:end], n)]
        at = end
    return [p for p in [*parts, (essay[at:], None)] if p[0]]


def submission_view(s: dict) -> dict:
    result = s["result"] or {}
    return {**s, "scale_max": int(s["scale_max"] or (9 if s["exam"] == "IELTS" else 5)),
            "essay_parts": essay_parts(s["essay"], result.get("corrections") or [])}


# ── Học bài ──────────────────────────────────────────────────
def learn_view(data: dict, feedback: list, ai_enabled: bool) -> dict:
    """Danh sách bài giảng theo tuần (trạng thái khóa/mở, đã xong, hạn nộp) và dữ liệu cho course-learn.js."""
    tests = {t["lecture_id"]: t for t in data["tests"]}
    passed = set(data["passed_test_ids"])
    done_ids = {p["lecture_id"] for p in data["lecture_progress"] if p["completed"]}
    with_material = {m["lecture_id"] for m in data["materials"]}
    rows, previous = [], None
    for lecture in data["lectures"]:
        test = tests.get(lecture["id"])
        before = tests.get(previous["id"]) if previous else None
        done = test["id"] in passed if test else lecture["id"] in done_ids
        rows.append({
            **lecture, "test": test, "done": done, "has_material": lecture["id"] in with_material,
            "unlocked": not before or before["id"] in passed,   # bài trước có bài kiểm tra thì phải đạt mới mở bài sau
            "new_week": not previous or previous["week_number"] != lecture["week_number"],
            "deadline": deadline(lecture["due_at"]), "remind": bool(test) and not done,
        })
        previous = lecture
    return {
        "course": data["course"], "percent": data["enrollment"]["progress_percent"] or 0, "lectures": rows,
        "grouped": any(x["week_number"] for x in rows),
        "page_data": {
            "lectures": [{k: x[k] for k in ("id", "title", "skill", "description", "duration_minutes", "video_path", "video_duration",
                                            "due_at", "unlocked")} for x in rows],
            "tests": data["tests"], "materials": data["materials"], "feedback": feedback, "passed_test_ids": data["passed_test_ids"],
            "lecture_progress": data["lecture_progress"], "video_complete_percent": data["video_complete_percent"], "ai_enabled": ai_enabled,
        },
    }


# ── Làm bài ──────────────────────────────────────────────────
def take_error(source: str, e) -> dict:
    """Thông báo khi không mở được bài làm, kèm nơi quay lại. `e` là HTTPError của test_info()."""
    if e.status == 403:
        return {"title": "Chưa đăng ký khóa học", "message": e.message, "back": "courses.html"}
    if e.status == 409 and (e.data or {}).get("course_id"):
        return {"title": "Chưa xem đủ video bài giảng", "message": e.message, "back": f"course-learn.html?id={e.data['course_id']}"}
    if e.status == 422:
        return {"title": "Bài thi chưa sẵn sàng", "message": e.message, "back": "my-learning.html" if source == "course" else "mock-test.html"}
    return {"title": "Không tìm thấy", "message": e.message, "back": "courses.html"}


def take_view(source: str, info: dict) -> dict:
    """Màn hình trước khi bắt đầu làm bài."""
    test, attempts, last = info["test"], info["attempts"], info["last_result"]
    minutes, limit = test["duration_minutes"] or 0, attempts["max"]
    if source == "course":
        kind, subtitle = "Bài kiểm tra khóa học", test["course_title"]
        back = f"course-learn.html?id={test['course_id']}" + (f"&lecture={test['lecture_id']}" if test["lecture_id"] else "")
    else:
        practice = test["type"] == "luyen_de"
        kind, subtitle, back = "Luyện đề" if practice else "Test thử", test["category_name"] or "", "practice.html" if practice else "mock-test.html"
    stats = [
        ("Số câu", info["question_count"], f"{info['section_count']} phần nghe/đọc" if info["section_count"] else "câu hỏi"),
        ("Thời gian", f"{minutes} phút" if minutes > 0 else "Tự do", "tính từ lúc bắt đầu" if minutes > 0 else "không giới hạn"),
        ("Lượt làm", f"{attempts['used']}/{limit}" if limit else attempts["used"], f"còn {attempts['left']} lượt" if limit else "không giới hạn lượt"),
        ("Điểm cao nhất", "—" if attempts["best_score"] is None else f"{js_round(attempts['best_score'])}%", f"đạt từ {test['pass_percent'] or 60}%"),
    ]
    shuffled = " và ".join(text for on, text in ((test["shuffle_questions"], "thứ tự câu hỏi"), (test["shuffle_options"], "thứ tự đáp án")) if on)
    open_ = attempts["open"]
    left = None
    if open_ and open_["deadline_at"]:
        left = max(0, js_round((open_["deadline_at"] - info["server_now"]).total_seconds()))
    if open_:
        button = "Nộp bài" if left == 0 else "Làm tiếp"
    elif not attempts["can_start"]:
        button = "Đã hết lượt làm bài"
    else:
        button = "Làm lại" if attempts["used"] else "Bắt đầu làm bài"
    return {
        "source": source, "test": test, "kind": kind, "subtitle": subtitle, "back": back, "stats": stats, "minutes": minutes, "max_attempts": limit,
        "shuffled": shuffled, "last": last, "open": open_, "left": None if left is None else f"{left // 60:02d}:{left % 60:02d}", "time_up": left == 0,
        "button": button, "can_start": attempts["can_start"], "deadline": deadline(test.get("due_at")),
    }


# ── Bảng điều khiển giảng viên ───────────────────────────────
def gv_overview(stats: dict, lecture_count: int) -> dict:
    """Bốn thẻ số liệu và biểu đồ số học viên theo khóa ở mục Tổng quan."""
    courses = stats["per_course"]
    most = max([1, *(c["student_count"] for c in courses)])
    average = js_round(sum(c["avg_progress"] or 0 for c in courses) / len(courses)) if courses else None
    return {"students": stats["total_students"], "courses": stats["total_courses"], "lectures": lecture_count,
            "progress": "—" if average is None else f"{average}%",
            "per_course": [{**c, "width": js_round(c["student_count"] / most * 100)} for c in courses]}
