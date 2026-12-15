"""Nghiệp vụ học tập dùng chung: hạn nộp theo tuần, tiến độ, đoạn video đã xem (server.js dòng 164–486)."""
from __future__ import annotations

import math
from datetime import datetime, timedelta, timezone

from . import db
from .notify import notify

VN_TZ = timezone(timedelta(hours=7))  # giờ Việt Nam, không đổi giờ mùa hè
# Học viên phải xem ít nhất bấy nhiêu % video thì bài giảng mới tính là đã xem và mới được làm bài kiểm tra
VIDEO_COMPLETE_PERCENT = 80


def _aware(dt: datetime) -> datetime:
    return dt if dt.tzinfo else dt.astimezone()


def week_due_at(activated_at, week, due_weekday, due_time) -> datetime | None:
    """Hạn tuần 1 = mốc "thứ X, giờ Y" đầu tiên cách lúc kích hoạt ít nhất 7 ngày; tuần N cộng thêm 7×(N−1) ngày."""
    if not activated_at or not week or not due_weekday or not due_time:
        return None
    hour, minute = (int(x) for x in str(due_time).split(":")[:2])
    earliest = _aware(activated_at).astimezone(VN_TZ) + timedelta(days=7)
    earliest = earliest.replace(second=earliest.second, microsecond=earliest.microsecond)
    due = earliest.replace(hour=hour, minute=minute, second=0, microsecond=0)
    iso_weekday = due.isoweekday()  # 1 = Thứ 2 … 7 = Chủ nhật
    due += timedelta(days=(due_weekday - iso_weekday + 7) % 7)
    if due < earliest:
        due += timedelta(days=7)
    due += timedelta(days=7 * (week - 1))
    return due.astimezone(timezone.utc)


def format_vn_datetime(dt: datetime) -> str:
    """Ví dụ "Thứ 7, 26/09 lúc 21:00"."""
    d = _aware(dt).astimezone(VN_TZ)
    weekday = ["Thứ 2", "Thứ 3", "Thứ 4", "Thứ 5", "Thứ 6", "Thứ 7", "Chủ nhật"][d.weekday()]
    return f"{weekday}, {d:%d/%m} lúc {d:%H:%M}"


def _ts(dt) -> float:
    return dt.timestamp() if dt else 0


async def pending_deadlines(user_id: int) -> list[dict]:
    """Bài kiểm tra chưa đạt có hạn nộp của học viên, sắp theo hạn tăng dần."""
    rows = await db.query(
        """SELECT c.id AS course_id, c.title AS course_title, c.due_weekday, c.due_time, e.activated_at,
                  l.id AS lecture_id, l.title AS lecture_title, l.week_number,
                  t.id AS test_id, t.title AS test_title
           FROM enrollments e
           JOIN courses c  ON c.id = e.course_id
           JOIN lectures l ON l.course_id = c.id AND l.week_number IS NOT NULL
           JOIN tests t    ON t.lecture_id = l.id
           WHERE e.user_id = ? AND e.status IN ('active','completed') AND c.due_weekday IS NOT NULL
             AND NOT EXISTS (SELECT 1 FROM test_results r WHERE r.test_id = t.id AND r.user_id = ? AND r.passed = 1)""",
        [user_id, user_id])
    items = [{
        "course_id": r["course_id"], "course_title": r["course_title"], "lecture_id": r["lecture_id"],
        "lecture_title": r["lecture_title"], "test_id": r["test_id"], "test_title": r["test_title"], "week": r["week_number"],
        "due_at": week_due_at(r["activated_at"], r["week_number"], r["due_weekday"], r["due_time"]),
    } for r in rows]
    return sorted(items, key=lambda x: _ts(x["due_at"]))


async def calc_progress(user_id: int, course_id) -> int:
    """Bài "hoàn thành" khi: có test → test đã đạt; không có test → lecture_progress.completed = 1."""
    total = (await db.query_one("SELECT COUNT(*) AS total FROM lectures WHERE course_id=?", [course_id]))["total"]
    if total == 0:
        return 0
    done = (await db.query_one(
        """SELECT COUNT(*) AS done FROM lectures l
           WHERE l.course_id = ?
             AND (
               EXISTS (
                 SELECT 1 FROM tests t
                 JOIN test_results tr ON tr.test_id = t.id
                 WHERE t.lecture_id = l.id AND tr.user_id = ? AND tr.passed = 1
               )
               OR (
                 NOT EXISTS (SELECT 1 FROM tests t2 WHERE t2.lecture_id = l.id)
                 AND EXISTS (
                   SELECT 1 FROM lecture_progress lp
                   WHERE lp.lecture_id = l.id AND lp.user_id = ? AND lp.completed = 1
                 )
               )
             )""", [course_id, user_id, user_id]))["done"]
    return js_round(done / total * 100)


def js_round(x: float) -> int:
    """Math.round của JS (làm tròn .5 lên), khác round() của Python (làm tròn về số chẵn)."""
    return math.floor(x + 0.5)


async def complete_lecture(user_id: int, lecture_id, course_id) -> int:
    """Đánh dấu bài giảng hoàn thành và cập nhật tiến độ đăng ký học."""
    await db.query(
        """INSERT INTO lecture_progress (user_id, lecture_id, completed, watched_at)
           VALUES (?,?,1,NOW())
           ON CONFLICT (user_id, lecture_id) DO UPDATE SET completed=1, watched_at=NOW()""", [user_id, lecture_id])
    pct = await calc_progress(user_id, course_id)
    await db.query("UPDATE enrollments SET progress_percent=? WHERE user_id=? AND course_id=?", [pct, user_id, course_id])
    # Học viên vừa học xong toàn bộ khóa: báo giảng viên vào xác nhận hoàn thành (mỗi lượt học báo một lần)
    if pct >= 100:
        info = await db.query_one(
            """SELECT e.id, e.status, c.teacher_id, c.title, u.name FROM enrollments e
               JOIN courses c ON c.id=e.course_id JOIN users u ON u.id=e.user_id
               WHERE e.user_id=? AND e.course_id=?""", [user_id, course_id])
        if info and info["status"] == "active":
            await notify(info["teacher_id"], type="student_finished", title=f"{info['name']} đã học xong khóa \"{info['title']}\"",
                         body="Học viên đã hoàn thành mọi bài giảng và bài kiểm tra. Kiểm tra kết quả rồi xác nhận hoàn thành cho học viên.",
                         link="dashboard-gv.html#students", dedupe_key=f"student_finished:{info['id']}")
    return pct


def merge_ranges(ranges: list) -> list:
    """Gộp các đoạn video đã xem chồng lên nhau để tua lại xem nhiều lần không bị tính trùng."""
    merged: list = []
    for s, e in sorted((list(r) for r in ranges), key=lambda r: r[0]):
        if merged and s <= merged[-1][1] + 1:
            merged[-1][1] = max(merged[-1][1], e)
        else:
            merged.append([s, e])
    return merged


def _num(v) -> float:
    try:
        return float(v)
    except (TypeError, ValueError):
        return math.nan


def sanitize_ranges(value, duration) -> list:
    """Chỉ nhận đoạn hợp lệ: số, nằm trong thời lượng video, bắt đầu < kết thúc."""
    if not isinstance(value, list):
        return []
    out = []
    for r in value[:500]:
        if not isinstance(r, list) or len(r) < 2:
            continue
        a, b = _num(r[0]), _num(r[1])
        if not (math.isfinite(a) and math.isfinite(b)):
            continue
        s = max(0, math.floor(a))
        e = min(duration, math.ceil(b))
        if s < e:
            out.append([s, e])
    return out


def parse_duration_seconds(value) -> int | None:
    """Thời lượng (giây) do trình duyệt đọc được khi chọn tệp; ngoài khoảng hợp lệ thì bỏ qua."""
    v = _num(value)
    if not math.isfinite(v):
        return None
    sec = js_round(v)
    return sec if 0 < sec <= 24 * 3600 else None


async def video_gate_message(user_id: int, lecture_id) -> str | None:
    """Học viên chỉ được làm bài kiểm tra gắn với bài giảng có video khi đã xem đủ video."""
    if not lecture_id:
        return None
    row = await db.query_one(
        """SELECT l.video_path, lp.completed
           FROM lectures l
           LEFT JOIN lecture_progress lp ON lp.lecture_id = l.id AND lp.user_id = ?
           WHERE l.id = ?""", [user_id, lecture_id])
    if not row or not row["video_path"] or row["completed"]:
        return None
    return f"Bạn cần xem ít nhất {VIDEO_COMPLETE_PERCENT}% video bài giảng trước khi làm bài kiểm tra."
