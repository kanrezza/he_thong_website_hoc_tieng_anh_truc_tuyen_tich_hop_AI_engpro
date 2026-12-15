"""Thông báo trong chuông, email nhắc hạn nộp và hỏi đáp dưới bài giảng (server.js dòng 5055–5408)."""
from __future__ import annotations

import re
import sys
from datetime import timedelta

from fastapi import APIRouter, Request

from .. import config, db, mailer, security
from .. import jsutil as js
from ..exams import now_utc
from ..http import body, err, ok
from ..learning import format_vn_datetime, pending_deadlines
from ..notify import notify

router = APIRouter()

DEADLINE_SOON = timedelta(hours=48)
DEADLINE_RECENT = timedelta(days=7)


def _iso(dt) -> str:
    return dt.strftime("%Y-%m-%dT%H:%M:%S.") + f"{dt.microsecond // 1000:03d}Z"


async def create_deadline_notifications(user_id: int) -> None:
    """Nhắc hạn nộp, tạo lúc người dùng mở thông báo. Khóa chống trùng gồm cả thời điểm hạn."""
    now = now_utc()
    for d in await pending_deadlines(user_id):
        if not d["due_at"]:
            continue
        diff = d["due_at"] - now
        link = f"course-learn.html?id={d['course_id']}&lecture={d['lecture_id']}"
        key = f"{d['test_id']}:{_iso(d['due_at'])}"
        if timedelta(0) < diff <= DEADLINE_SOON:
            await notify(user_id, type="deadline_soon", title=f"Sắp đến hạn: {d['test_title']}",
                         body=f"Khóa {d['course_title']} · hạn {format_vn_datetime(d['due_at'])}.", link=link,
                         dedupe_key=f"deadline_soon:{key}")
        elif diff <= timedelta(0) and -diff <= DEADLINE_RECENT:
            await notify(user_id, type="deadline_overdue", title=f"Đã quá hạn: {d['test_title']}",
                         body=f"Hạn là {format_vn_datetime(d['due_at'])}. Bạn vẫn nộp được, bài sẽ được ghi nhận là nộp muộn.",
                         link=link, dedupe_key=f"deadline_overdue:{key}")


@router.get("/api/notifications")
async def list_notifications(request: Request):
    user = security.auth_required(request)
    if user["role"] == "user":
        await create_deadline_notifications(user["id"])
    items = await db.query(
        """SELECT id, type, title, body, link, read_at IS NOT NULL AS is_read, created_at
           FROM notifications WHERE user_id=? ORDER BY created_at DESC, id DESC LIMIT 20""", [user["id"]])
    unread = (await db.query_one("SELECT COUNT(*) AS unread FROM notifications WHERE user_id=? AND read_at IS NULL", [user["id"]]))["unread"]
    return ok({"unread": unread, "items": items})


@router.post("/api/notifications/read")
async def read_notifications(request: Request):
    user = security.auth_required(request)
    b = await body(request)
    all_ = js.truthy(b.get("all"))
    nid = js.number(b.get("id")) if "id" in b else float("nan")
    if not all_ and not (nid == nid and nid.is_integer() and abs(nid) != float("inf")):
        return err("Thiếu thông báo cần đánh dấu")
    await db.query(f"UPDATE notifications SET read_at = NOW() WHERE user_id=? AND read_at IS NULL {'' if all_ else 'AND id=?'}",
                   [user["id"]] if all_ else [user["id"], int(nid)])
    return ok()


# ── Email nhắc hạn nộp ───────────────────────────────────────
REMINDER_WINDOW = timedelta(hours=24)
_reminder_running = False


def relative_hours(delta: timedelta) -> str:
    ms = delta.total_seconds() * 1000
    hours = int(ms // 3600000)
    return f"còn {hours} giờ" if hours >= 1 else f"còn {max(1, int(ms // 60000))} phút"


async def send_deadline_reminder_emails() -> dict:
    global _reminder_running
    if _reminder_running:
        return {"skipped": True}
    _reminder_running = True
    stats = {"users_checked": 0, "emails_sent": 0, "deadlines": 0, "failed": 0}
    try:
        users = await db.query(
            """SELECT DISTINCT u.id, u.name, u.email FROM users u
               JOIN enrollments e ON e.user_id=u.id AND e.status IN ('active','completed')
               JOIN courses c ON c.id=e.course_id AND c.due_weekday IS NOT NULL
               WHERE u.role='user' AND u.status='active' AND u.deleted_at IS NULL AND u.email_reminders=1""")
        now = now_utc()
        app_url = config.APP_URL
        for user in users:
            stats["users_checked"] += 1
            upcoming = [d for d in await pending_deadlines(user["id"])
                        if d["due_at"] and d["due_at"] > now and d["due_at"] - now <= REMINDER_WINDOW]
            fresh = []
            for d in upcoming:
                key = f"deadline:{d['test_id']}:{_iso(d['due_at'])}"
                claimed = await db.query(
                    "INSERT INTO email_reminders (user_id, dedupe_key) VALUES (?,?) ON CONFLICT DO NOTHING RETURNING id", [user["id"], key])
                if claimed.affected_rows:
                    fresh.append({**d, "key": key})
            if not fresh:
                continue
            try:
                await mailer.send_deadline_reminder(user["email"], user["name"], [{
                    "test_title": d["test_title"], "course_title": d["course_title"],
                    "due_text": format_vn_datetime(d["due_at"]), "left_text": relative_hours(d["due_at"] - now),
                    "link": f"{app_url}/pages/course-learn.html?id={d['course_id']}&lecture={d['lecture_id']}" if app_url else None,
                } for d in fresh])
                stats["emails_sent"] += 1
                stats["deadlines"] += len(fresh)
            except Exception as e:  # noqa: BLE001
                stats["failed"] += 1
                print("Không gửi được email nhắc hạn cho", user["email"], e, file=sys.stderr, flush=True)
                await db.query("DELETE FROM email_reminders WHERE user_id=? AND dedupe_key IN (?)", [user["id"], [d["key"] for d in fresh]])
        return stats
    finally:
        _reminder_running = False


@router.post("/api/admin/reminders/run")
async def run_reminders(request: Request):
    security.role_required(request, "admin")
    return ok(await send_deadline_reminder_emails())


# ── Hỏi đáp dưới bài giảng ───────────────────────────────────
QA_MIN, QA_MAX = 5, 2000


async def lecture_qa_access(user: dict, lecture_id) -> dict:
    """Vai trò với hỏi đáp một bài giảng: teacher | admin | student | None."""
    if not re.fullmatch(r"\d+", js.string(lecture_id)):
        return {}
    lecture = await db.query_one(
        """SELECT l.id, l.title, l.course_id, c.teacher_id, c.title AS course_title
           FROM lectures l JOIN courses c ON c.id=l.course_id WHERE l.id=?""", [lecture_id])
    if not lecture:
        return {}
    if user["role"] == "admin":
        return {"lecture": lecture, "role": "admin"}
    if user["role"] == "gv":
        return {"lecture": lecture, "role": "teacher" if lecture["teacher_id"] == user["id"] else None}
    enrolled = await db.query_one(
        "SELECT 1 AS ok FROM enrollments WHERE user_id=? AND course_id=? AND status IN ('active','completed')",
        [user["id"], lecture["course_id"]])
    return {"lecture": lecture, "role": "student" if enrolled else None}


async def qa_question_access(user: dict, question_id) -> dict:
    if not re.fullmatch(r"\d+", js.string(question_id)):
        return {}
    question = await db.query_one("SELECT * FROM lecture_questions WHERE id=?", [question_id])
    if not question:
        return {}
    return {"question": question, **(await lecture_qa_access(user, question["lecture_id"]))}


def qa_text(value) -> str:
    return re.sub(r"\r\n?", "\n", js.string(value)).strip()


def qa_snippet(text: str) -> str:
    return text[:117] + "..." if len(text) > 120 else text


async def load_qa_threads(user: dict, role, where_sql: str, params: list) -> list:
    questions = await db.query(
        f"""SELECT q.id, q.lecture_id, q.course_id, q.user_id, q.content, q.video_time, q.status, q.created_at, q.updated_at,
                   u.name AS author_name, u.avatar AS author_avatar, l.title AS lecture_title, c.title AS course_title, c.teacher_id
            FROM lecture_questions q
            JOIN users u    ON u.id = q.user_id
            JOIN lectures l ON l.id = q.lecture_id
            JOIN courses c  ON c.id = q.course_id
            WHERE {where_sql}
            ORDER BY q.updated_at DESC, q.id DESC LIMIT 200""", params)
    ids = [q["id"] for q in questions]
    answers = await db.query(
        """SELECT a.id, a.question_id, a.user_id, a.content, a.is_teacher, a.created_at, u.name AS author_name, u.avatar AS author_avatar
           FROM lecture_answers a JOIN users u ON u.id=a.user_id
           WHERE a.question_id IN (?) ORDER BY a.created_at, a.id""", [ids]) if ids else []
    out = []
    for q in questions:
        staff = role == "admin" or ((role == "teacher" or user["role"] == "gv") and q["teacher_id"] == user["id"])
        mine = q["user_id"] == user["id"]
        out.append({
            "id": q["id"], "lecture_id": q["lecture_id"], "course_id": q["course_id"], "lecture_title": q["lecture_title"],
            "course_title": q["course_title"], "content": q["content"], "video_time": q["video_time"], "status": q["status"],
            "created_at": q["created_at"], "updated_at": q["updated_at"],
            "author": {"name": q["author_name"], "avatar": q["author_avatar"], "is_me": mine},
            "can_reply": staff or mine, "can_resolve": staff or mine, "can_delete": staff or mine,
            "answers": [{
                "id": a["id"], "content": a["content"], "created_at": a["created_at"], "is_teacher": bool(a["is_teacher"]),
                "author": {"name": a["author_name"], "avatar": a["author_avatar"], "is_me": a["user_id"] == user["id"]},
                "can_delete": staff or a["user_id"] == user["id"],
            } for a in answers if a["question_id"] == q["id"]],
        })
    return out


@router.get("/api/lectures/{id}/questions")
async def lecture_questions(request: Request, id: str):
    user = security.auth_required(request)
    acc = await lecture_qa_access(user, id)
    if not acc.get("lecture"):
        return err("Không tìm thấy bài giảng", 404)
    if not acc["role"]:
        return err("Bạn cần đăng ký khóa học để xem hỏi đáp", 403)
    items = await load_qa_threads(user, acc["role"], "q.lecture_id=?", [acc["lecture"]["id"]])
    return ok({"items": items, "can_ask": acc["role"] == "student", "role": acc["role"]})


@router.post("/api/lectures/{id}/questions")
async def ask_question(request: Request, id: str):
    user = security.auth_required(request)
    b = await body(request)
    content = qa_text(b.get("content"))
    if len(content) < QA_MIN:
        return err(f"Câu hỏi cần ít nhất {QA_MIN} ký tự")
    if len(content) > QA_MAX:
        return err(f"Câu hỏi tối đa {QA_MAX} ký tự")
    vt = b.get("video_time")
    video_time = int(vt) if js.is_integer(vt) and 0 <= vt < 24 * 3600 else None
    acc = await lecture_qa_access(user, id)
    lecture = acc.get("lecture")
    if not lecture:
        return err("Không tìm thấy bài giảng", 404)
    if acc["role"] != "student":
        return err("Chỉ học viên đang học khóa này mới đặt câu hỏi được", 403)
    if security.rate_limited(f"qa:{user['id']}", 30, 60 * 60 * 1000):
        return err("Bạn đặt câu hỏi quá nhanh, vui lòng thử lại sau", 429)
    created = await db.query(
        "INSERT INTO lecture_questions (lecture_id, course_id, user_id, content, video_time) VALUES (?,?,?,?,?) RETURNING id",
        [lecture["id"], lecture["course_id"], user["id"], content, video_time])
    await notify(lecture["teacher_id"], type="qa_question", title=f"Câu hỏi mới ở bài {lecture['title']}",
                 body=f"{user['name']}: {qa_snippet(content)}", link=f"dashboard-gv.html#qa-{created.insert_id}")
    return ok({"id": created.insert_id}, 201)


@router.post("/api/lecture-questions/{id}/answers")
async def answer_question(request: Request, id: str):
    user = security.auth_required(request)
    content = qa_text((await body(request)).get("content"))
    if len(content) < 2:
        return err("Vui lòng nhập nội dung trả lời")
    if len(content) > QA_MAX:
        return err(f"Trả lời tối đa {QA_MAX} ký tự")
    acc = await qa_question_access(user, id)
    question = acc.get("question")
    if not question:
        return err("Không tìm thấy câu hỏi", 404)
    lecture, role = acc.get("lecture"), acc.get("role")
    staff = role in ("teacher", "admin")
    if not staff and question["user_id"] != user["id"]:
        return err("Chỉ giảng viên hoặc người hỏi mới trả lời được", 403)
    if not staff and role != "student":
        return err("Bạn không còn học khóa này", 403)
    if security.rate_limited(f"qa:{user['id']}", 60, 60 * 60 * 1000):
        return err("Bạn gửi quá nhanh, vui lòng thử lại sau", 429)
    created = await db.query(
        "INSERT INTO lecture_answers (question_id, user_id, content, is_teacher) VALUES (?,?,?,?) RETURNING id",
        [question["id"], user["id"], content, 1 if staff else 0])
    await db.query("UPDATE lecture_questions SET status=?, updated_at=NOW() WHERE id=?", ["answered" if staff else "open", question["id"]])
    if staff and question["user_id"] != user["id"]:
        await notify(question["user_id"], type="qa_answer", title="Giảng viên đã trả lời câu hỏi của bạn",
                     body=f"Bài {lecture['title']}: {qa_snippet(content)}",
                     link=f"course-learn.html?id={lecture['course_id']}&lecture={lecture['id']}#qa-{question['id']}")
    elif not staff:
        await notify(lecture["teacher_id"], type="qa_followup", title=f"Học viên hỏi thêm ở bài {lecture['title']}",
                     body=f"{user['name']}: {qa_snippet(content)}", link=f"dashboard-gv.html#qa-{question['id']}")
    return ok({"id": created.insert_id}, 201)


@router.put("/api/lecture-questions/{id}")
async def set_question_status(request: Request, id: str):
    user = security.auth_required(request)
    status = (await body(request)).get("status")
    if status not in ("resolved", "open"):
        return err("Trạng thái không hợp lệ")
    acc = await qa_question_access(user, id)
    question = acc.get("question")
    if not question:
        return err("Không tìm thấy câu hỏi", 404)
    staff = acc.get("role") in ("teacher", "admin")
    if not staff and question["user_id"] != user["id"]:
        return err("Không có quyền", 403)
    if status == "open":
        teacher_answer = await db.query_one("SELECT 1 AS ok FROM lecture_answers WHERE question_id=? AND is_teacher=1 LIMIT 1", [question["id"]])
        status = "answered" if teacher_answer else "open"
    await db.query("UPDATE lecture_questions SET status=? WHERE id=?", [status, question["id"]])
    return ok({"status": status})


@router.delete("/api/lecture-questions/{id}")
async def delete_question(request: Request, id: str):
    user = security.auth_required(request)
    acc = await qa_question_access(user, id)
    question = acc.get("question")
    if not question:
        return err("Không tìm thấy câu hỏi", 404)
    if not (acc.get("role") in ("teacher", "admin") or question["user_id"] == user["id"]):
        return err("Không có quyền", 403)
    await db.query("DELETE FROM lecture_questions WHERE id=?", [question["id"]])
    return ok()


@router.delete("/api/lecture-answers/{id}")
async def delete_answer(request: Request, id: str):
    user = security.auth_required(request)
    if not re.fullmatch(r"\d+", id):
        return err("Không tìm thấy trả lời", 404)
    answer = await db.query_one("SELECT id, question_id, user_id FROM lecture_answers WHERE id=?", [id])
    if not answer:
        return err("Không tìm thấy trả lời", 404)
    acc = await qa_question_access(user, answer["question_id"])
    question = acc.get("question")
    if not (acc.get("role") in ("teacher", "admin") or answer["user_id"] == user["id"]):
        return err("Không có quyền", 403)
    await db.query("DELETE FROM lecture_answers WHERE id=?", [answer["id"]])
    teacher_answer = await db.query_one("SELECT 1 AS ok FROM lecture_answers WHERE question_id=? AND is_teacher=1 LIMIT 1", [question["id"]])
    if not teacher_answer and question["status"] == "answered":
        await db.query("UPDATE lecture_questions SET status='open' WHERE id=?", [question["id"]])
    return ok()


@router.get("/api/gv/questions")
async def gv_questions(request: Request, status: str | None = None, course_id: str | None = None):
    user = security.role_required(request, "gv")
    where, params = "c.teacher_id=?", [user["id"]]
    if status in ("open", "answered", "resolved"):
        where += " AND q.status=?"
        params.append(status)
    if re.fullmatch(r"\d+", course_id or ""):
        where += " AND q.course_id=?"
        params.append(course_id)
    items = await load_qa_threads(user, "teacher", where, params)
    counts = await db.query_one(
        """SELECT COUNT(*) FILTER (WHERE q.status='open') AS open, COUNT(*) FILTER (WHERE q.status='answered') AS answered,
                  COUNT(*) FILTER (WHERE q.status='resolved') AS resolved
           FROM lecture_questions q JOIN courses c ON c.id=q.course_id WHERE c.teacher_id=?""", [user["id"]])
    return ok({"items": items, "counts": counts})
