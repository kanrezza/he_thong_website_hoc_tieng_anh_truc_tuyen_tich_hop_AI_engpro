"""Khóa học: kiểm tra dữ liệu, điều kiện gửi duyệt, nội dung khóa (server.js dòng 2036–2200, 2607–2642)."""
from __future__ import annotations

import math
import re

from . import db
from . import jsutil as js
from .http import HTTPError

COURSE_PENDING_MESSAGE = "Khóa học đang chờ admin duyệt nên tạm thời không sửa được. Hãy rút yêu cầu duyệt nếu cần chỉnh sửa."
MAX_COURSE_PRICE = 100_000_000
MIN_DESCRIPTION_LENGTH = 30
MISSING = object()  # trường không có trong body (undefined của JS)


def parse_objectives(value) -> list[str]:
    """Mục tiêu: chuỗi nhiều dòng hoặc mảng, bỏ gạch đầu dòng, chỉ giữ dòng không rỗng."""
    lines = value if isinstance(value, list) else js.string(value).split("\n")
    out = (re.sub(r"^\s*[-•*+]\s*", "", js.string(line)).strip() for line in lines)
    return [line for line in out if line]


def course_level_input(body: dict) -> dict:
    out: dict = {}
    if "level" in body:
        if body["level"] not in ("Cơ bản", "Trung cấp", "Nâng cao"):
            return {"error": "Trình độ không hợp lệ"}
        out["level"] = body["level"]
    for key in ("band_from", "band_to"):
        if key not in body:
            continue
        value = js.string(body[key]).strip()
        if len(value) > 20:
            return {"error": "Band tối đa 20 ký tự"}
        out[key] = value
    return out


def course_info_input(body: dict, current: dict | None) -> dict:
    """Thông tin chung của khóa học. Khi sửa, trường không gửi thì giữ nguyên."""
    out: dict = {}
    if "title" in body or not current:
        out["title"] = js.string(body.get("title")).strip()
        if not out["title"]:
            return {"error": "Thiếu tên khóa học"}
        if len(out["title"]) > 200:
            return {"error": "Tên khóa học tối đa 200 ký tự"}
    if "category_id" in body:
        v = body["category_id"]
        if v is None or v == "":
            out["category_id"] = None
        else:
            n = js.number(v)
            if not (math.isfinite(n) and n.is_integer()):
                return {"error": "Danh mục không hợp lệ"}
            out["category_id"] = int(n)
    if "description" in body:
        out["description"] = js.string(body["description"]).strip() or None
        if out["description"] and len(out["description"]) > 5000:
            return {"error": "Mô tả tối đa 5000 ký tự"}
    if "objectives" in body:
        lst = parse_objectives(body["objectives"])
        if len(lst) > 12:
            return {"error": "Tối đa 12 mục tiêu"}
        if any(len(line) > 200 for line in lst):
            return {"error": "Mỗi mục tiêu tối đa 200 ký tự"}
        out["objectives"] = "\n".join(lst) if lst else None
    if "price" in body:
        v = body["price"]
        price = 0.0 if v is None or v == "" else js.number(v)
        if not (math.isfinite(price) and price.is_integer()) or price < 0 or price > MAX_COURSE_PRICE:
            return {"error": "Học phí phải là số nguyên từ 0 đến 100.000.000 đồng"}
        out["price"] = int(price)
    meta = course_level_input(body)
    if "error" in meta:
        return meta
    return {**out, **meta}


async def category_exists(cid) -> bool:
    return bool(await db.query_one("SELECT id FROM categories WHERE id=?", [cid]))


COURSE_STATUS_SQL = {
    "course": "SELECT status FROM courses WHERE id=? AND teacher_id=?",
    "lecture": "SELECT c.status FROM lectures l JOIN courses c ON c.id=l.course_id WHERE l.id=? AND c.teacher_id=?",
    "test": "SELECT c.status FROM tests t JOIN courses c ON c.id=t.course_id WHERE t.id=? AND c.teacher_id=?",
    "material": "SELECT c.status FROM materials m JOIN courses c ON c.id=m.course_id WHERE m.id=? AND c.teacher_id=?",
}


async def block_while_pending(kind: str, id_, teacher_id) -> None:
    """GV không sửa được nội dung khi khóa đang chờ duyệt: ném lỗi 409."""
    if not re.fullmatch(r"\d+", js.string(id_)):
        return
    row = await db.query_one(COURSE_STATUS_SQL[kind], [id_, teacher_id])
    if row and row["status"] == "pending":
        raise HTTPError(COURSE_PENDING_MESSAGE, 409)


async def section_audio_files(where_sql: str, params: list) -> list[str]:
    rows = await db.query(f"SELECT audio_path FROM test_sections WHERE audio_path IS NOT NULL AND {where_sql}", params)
    return [r["audio_path"] for r in rows]


def course_checklist(course: dict, objectives: list, lectures: list, tests: list) -> dict:
    def names(lst):
        s = ", ".join(f'"{x["title"]}"' for x in lst[:3])
        return s + (f" và {len(lst) - 3} mục khác" if len(lst) > 3 else "")
    empty_lectures = [l for l in lectures if not l["has_video"] and not l["materials"]]
    empty_tests = [t for t in tests if not t["question_count"]]
    unscheduled = [l for l in lectures if not l["week_number"]] if course["due_weekday"] else []
    desc_len = len((course["description"] or "").strip())
    items = [
        {
            "key": "info", "label": "Tên, danh mục và mô tả khóa học",
            "ok": bool(course["title"] and course["category_id"] and desc_len >= MIN_DESCRIPTION_LENGTH),
            "hint": "Chưa chọn danh mục" if not course["category_id"]
            else f"Mô tả cần ít nhất {MIN_DESCRIPTION_LENGTH} ký tự (hiện có {desc_len})" if desc_len < MIN_DESCRIPTION_LENGTH else None,
        },
        {
            "key": "objectives", "label": "Mục tiêu khóa học", "ok": len(objectives) > 0,
            "hint": f"{len(objectives)} mục tiêu" if objectives else "Ghi ít nhất một mục tiêu, mỗi dòng một mục tiêu",
        },
        {"key": "lectures", "label": "Có ít nhất một bài giảng", "ok": len(lectures) > 0,
         "hint": f"{len(lectures)} bài giảng" if lectures else None},
        {
            "key": "content", "label": "Bài giảng nào cũng có video hoặc tài liệu", "ok": len(lectures) > 0 and not empty_lectures,
            "hint": f"Còn trống: {names(empty_lectures)}" if empty_lectures else None,
        },
        {
            "key": "tests", "label": "Bài kiểm tra nào cũng có câu hỏi", "ok": not empty_tests,
            "hint": f"Chưa có câu hỏi: {names(empty_tests)}" if empty_tests
            else f"{len(tests)} bài kiểm tra" if tests else "Khóa học chưa có bài kiểm tra (không bắt buộc)",
        },
        {
            "key": "weeks", "label": "Bài giảng đã xếp tuần theo hạn nộp", "ok": not unscheduled, "required": False,
            "hint": "Khóa học chưa đặt hạn nộp (không bắt buộc)" if not course["due_weekday"]
            else f"Chưa xếp tuần: {names(unscheduled)}" if unscheduled else None,
        },
    ]
    return {"items": items, "ready": all(i["ok"] or i.get("required") is False for i in items)}


async def course_outline(course_id) -> dict | None:
    """Toàn bộ nội dung khóa học và điều kiện gửi duyệt (trang soạn khóa của GV, trang duyệt của admin)."""
    if not re.fullmatch(r"\d+", js.string(course_id)):
        return None
    course = await db.query_one(
        """SELECT c.*, cat.name AS category_name, cat.type AS category_type,
                  (SELECT COUNT(*) FROM enrollments e WHERE e.course_id=c.id AND e.status IN ('active','completed')) AS student_count
           FROM courses c LEFT JOIN categories cat ON cat.id=c.category_id WHERE c.id=?""", [course_id])
    if not course:
        return None
    lectures = await db.query(
        """SELECT id, title, skill, description, duration_minutes, order_num, week_number,
                  video_path IS NOT NULL AS has_video, video_duration, video_size
           FROM lectures WHERE course_id=? ORDER BY order_num, id""", [course_id])
    materials = await db.query(
        """SELECT id, lecture_id, filename, filepath, filesize, filetype, description, created_at
           FROM materials WHERE course_id=? ORDER BY id""", [course_id])
    tests = await db.query(
        """SELECT t.id, t.lecture_id, t.title, t.duration_minutes, t.pass_percent, t.max_attempts, t.shuffle_questions, t.shuffle_options,
                  (SELECT COUNT(*) FROM questions q WHERE q.test_id=t.id) AS question_count,
                  (SELECT COUNT(*) FROM test_sections s WHERE s.test_id=t.id) AS section_count
           FROM tests t WHERE t.course_id=? ORDER BY t.id""", [course_id])
    lecture_ids = {l["id"] for l in lectures}
    for l in lectures:
        l["has_video"] = bool(l["has_video"])
        l["materials"] = [m for m in materials if m["lecture_id"] == l["id"]]
        l["tests"] = [t for t in tests if t["lecture_id"] == l["id"]]
    objectives = parse_objectives(course["objectives"])
    return {
        "course": {**course, "objectives_list": objectives},
        "lectures": lectures,
        "unattached": {
            "materials": [m for m in materials if m["lecture_id"] not in lecture_ids],
            "tests": [t for t in tests if t["lecture_id"] not in lecture_ids],
        },
        "stats": {
            "lectures": len(lectures),
            "videos": sum(1 for l in lectures if l["has_video"]),
            "video_seconds": sum(l["video_duration"] or 0 for l in lectures),
            "materials": len(materials),
            "tests": len(tests),
            "questions": sum(t["question_count"] for t in tests),
        },
        "checklist": course_checklist(course, objectives, lectures, tests),
    }


TEST_SETTING_DEFAULTS = {"pass_percent": 60, "max_attempts": 0, "shuffle_questions": 0, "shuffle_options": 0}


def test_settings_input(body: dict, current: dict) -> dict:
    """Thời gian, điểm đạt, số lượt làm và xáo trộn của một đề; trường không gửi thì giữ nguyên."""
    def as_int(key, lo, hi):
        v = body.get(key)
        if v is None or v == "":
            return current[key]
        n = js.number(v)
        return int(n) if math.isfinite(n) and n.is_integer() and lo <= n <= hi else None

    def flag(key):
        if key not in body:
            return current[key]
        v = body[key]
        return 1 if (v is True or (type(v) is int and v == 1) or v in ("1", "true", "on")) else 0

    out = {
        "duration_minutes": as_int("duration_minutes", 0, 300),
        "pass_percent": as_int("pass_percent", 0, 100),
        "max_attempts": as_int("max_attempts", 0, 20),
        "shuffle_questions": flag("shuffle_questions"),
        "shuffle_options": flag("shuffle_options"),
    }
    if out["duration_minutes"] is None:
        return {"error": "Thời gian làm bài phải từ 0 đến 300 phút (0 = không giới hạn)"}
    if out["pass_percent"] is None:
        return {"error": "Điểm đạt phải từ 0 đến 100%"}
    if out["max_attempts"] is None:
        return {"error": "Số lượt làm bài phải từ 0 đến 20 (0 = không giới hạn)"}
    return out


def parse_week_number(value):
    """Tuần của bài giảng: rỗng → None; ngoài 1–52 → MISSING (không hợp lệ)."""
    if value is None or value == "":
        return None
    n = js.number(value)
    return int(n) if math.isfinite(n) and n.is_integer() and 1 <= n <= 52 else MISSING
