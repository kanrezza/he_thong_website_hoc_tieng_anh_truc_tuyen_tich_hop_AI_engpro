"""Học viên: đăng ký khóa, học bài, xem video, làm bài (giữ giờ ở server), tài liệu và audio có kiểm tra quyền
(server.js dòng 117–154, 2955–3328, 4720–4810, 5531–5563)."""
from __future__ import annotations

import json
import math
import os
import re

from fastapi import APIRouter, Request
from fastapi.responses import PlainTextResponse

from .. import db, security, session
from .. import jsutil as js
from ..exams import (TEST_KINDS, attempt_expired, attempt_questions, attempt_summary, finalize_expired_attempts, finish_attempt,
                     load_takeable_test, load_test_content, now_utc, open_attempt, parse_json_object, sanitize_attempt_answers)
from ..files import AUDIO_DIR, CV_DIR, MATERIAL_DIR, media_file, protected_file
from ..http import HTTPError, body, err, ok
from ..learning import (VIDEO_COMPLETE_PERCENT, calc_progress, complete_lecture, js_round, merge_ranges, parse_duration_seconds,
                        sanitize_ranges, week_due_at)
from ..notify import notify
from ..security import parse_json_array

router = APIRouter()


def _login(request: Request) -> dict:
    user = session.get(request).user
    if not user:
        raise HTTPError("Chưa đăng nhập", 401)
    return user


# ── Tệp có kiểm tra quyền ────────────────────────────────────
@router.get("/uploads/materials/{file}")
async def material_file(request: Request, file: str):
    user = session.get(request).user
    if not user:
        return PlainTextResponse("Vui lòng đăng nhập để tải tài liệu", 401)
    name = os.path.basename(file)
    m = await db.query_one(
        "SELECT m.filename, m.course_id, c.teacher_id FROM materials m JOIN courses c ON c.id=m.course_id WHERE m.filepath=?",
        ["uploads/materials/" + name])
    if not m:
        return PlainTextResponse("Không tìm thấy tài liệu", 404)
    allowed = user["role"] == "admin" or (user["role"] == "gv" and m["teacher_id"] == user["id"])
    if not allowed and user["role"] == "user":
        allowed = bool(await db.query_one(
            "SELECT 1 AS ok FROM enrollments WHERE user_id=? AND course_id=? AND status IN ('active','completed')", [user["id"], m["course_id"]]))
    if not allowed:
        return PlainTextResponse("Bạn cần đăng ký khóa học để tải tài liệu này", 403)
    return protected_file(MATERIAL_DIR / name, m["filename"])


@router.get("/uploads/cv/{file}")
async def cv_file(request: Request, file: str):
    user = session.get(request).user
    if not user:
        return PlainTextResponse("Vui lòng đăng nhập", 401)
    name = os.path.basename(file)
    owner = await db.query_one("SELECT id, name FROM users WHERE cv_url=?", ["uploads/cv/" + name])
    if not owner:
        return PlainTextResponse("Không tìm thấy CV", 404)
    if user["role"] != "admin" and user["id"] != owner["id"]:
        return PlainTextResponse("Không có quyền xem CV này", 403)
    return protected_file(CV_DIR / name, f"CV {owner['name']}{os.path.splitext(name)[1]}", inline_pdf=True, allow_same_origin_frame=True)


@router.get("/api/sections/{sid}/audio")
async def section_audio(request: Request, sid: str):
    """Phát audio phần nghe. Admin; bài khóa học: GV dạy khóa hoặc học viên đã duyệt; test thử: mọi người khi đề đang mở."""
    user = security.auth_required(request)
    s = await db.query_one(
        """SELECT s.audio_path, s.admin_test_id, a.status AS admin_test_status, t.course_id, c.teacher_id
           FROM test_sections s LEFT JOIN tests t ON t.id = s.test_id LEFT JOIN courses c ON c.id = t.course_id
           LEFT JOIN admin_tests a ON a.id = s.admin_test_id WHERE s.id=?""", [sid])
    if not s or not s["audio_path"]:
        return err("Phần này chưa có audio", 404)
    allowed = user["role"] == "admin"
    if not allowed and s["admin_test_id"]:
        allowed = s["admin_test_status"] == "active"
    elif not allowed and user["role"] == "gv":
        allowed = s["teacher_id"] == user["id"]
    elif not allowed and user["role"] == "user":
        allowed = bool(await db.query_one(
            "SELECT id FROM enrollments WHERE user_id=? AND course_id=? AND status IN ('active','completed')", [user["id"], s["course_id"]]))
    if not allowed:
        return err("Bạn không có quyền nghe audio này", 403)
    return media_file(AUDIO_DIR, s["audio_path"])


# ── Đăng ký và học ───────────────────────────────────────────
@router.post("/api/user/enroll/{course_id}")
async def enroll(request: Request, course_id: str):
    user = _login(request)
    course = await db.query_one("SELECT id,title,price FROM courses WHERE id=? AND status='active'", [course_id])
    if not course:
        return err("Khóa học không tồn tại hoặc chưa được duyệt", 404)
    existing = await db.query_one("SELECT id,status FROM enrollments WHERE user_id=? AND course_id=?", [user["id"], course_id])
    if existing and existing["status"] != "rejected":
        return ok({"already": True, "status": existing["status"], "message": "Bạn đã gửi yêu cầu đăng ký khóa học này rồi"})
    if existing:
        await db.query("UPDATE enrollments SET status='pending', enrolled_at=NOW(), price=? WHERE id=? AND status='rejected'",
                       [course["price"], existing["id"]])
    else:
        await db.query("INSERT INTO enrollments (user_id,course_id,progress_percent,status,price) VALUES (?,?,0,'pending',?)",
                       [user["id"], course_id, course["price"]])
    paid = float(course["price"] or 0) > 0
    await notify(user["id"], type="enroll_pending",
                 title=f"Đã ghi nhận thanh toán khóa {course['title']}" if paid else f"Đã gửi đăng ký khóa {course['title']}",
                 body="Trung tâm sẽ xác nhận chuyển khoản và kích hoạt khóa học cho bạn trong vòng 24 giờ." if paid
                 else "Trung tâm sẽ duyệt đăng ký và kích hoạt khóa học cho bạn sớm.",
                 link="purchases.html" if paid else "my-learning.html")
    return ok({"enrolled": True, "pending": True, "course_id": course_id, "title": course["title"]})


async def enrollments_data(user_id: int) -> list:
    """Các khóa đã đăng ký kèm giao dịch VNPay gần nhất."""
    return await db.query("""
      SELECT c.id, c.title, c.description, COALESCE(e.price, c.price) AS price,
             cat.name AS category_name, cat.type AS category_type, u.name AS teacher_name,
             e.id AS enrollment_id, e.progress_percent, e.status AS enroll_status, e.enrolled_at,
             (SELECT COUNT(*) FROM lectures WHERE course_id=c.id) AS lecture_count,
             pay.txn_ref AS vnpay_txn_ref, pay.status AS vnpay_status, pay.transaction_no AS vnpay_transaction_no, pay.paid_at AS vnpay_paid_at
      FROM enrollments e
      JOIN courses c ON c.id = e.course_id
      LEFT JOIN categories cat ON cat.id = c.category_id
      LEFT JOIN users u ON u.id = c.teacher_id
      LEFT JOIN LATERAL (
        SELECT txn_ref, status, transaction_no, paid_at FROM payments
        WHERE enrollment_id = e.id ORDER BY (status='paid') DESC, created_at DESC LIMIT 1
      ) pay ON TRUE
      WHERE e.user_id = ? ORDER BY e.enrolled_at DESC""", [user_id])


@router.get("/api/user/courses")
async def my_courses(request: Request):
    return ok(await enrollments_data(_login(request)["id"]))


async def _latest_results(user_id, test_ids: list) -> dict:
    if not test_ids:
        return {}
    rows = await db.query(
        """SELECT tr.test_id, tr.score, tr.passed, tr.submitted_at FROM test_results tr
           INNER JOIN (SELECT test_id, MAX(submitted_at) AS latest FROM test_results WHERE user_id = ? AND test_id IN (?) GROUP BY test_id) mx
             ON mx.test_id = tr.test_id AND mx.latest = tr.submitted_at
           WHERE tr.user_id = ?""", [user_id, test_ids, user_id])
    return {r["test_id"]: r for r in rows}


@router.get("/api/user/progress-summary")
async def progress_summary(request: Request):
    user = _login(request)
    enrolls = await db.query(
        """SELECT e.course_id, e.progress_percent, e.status, c.title AS course_title, cat.name AS category_name, cat.type AS category_type
           FROM enrollments e JOIN courses c ON c.id = e.course_id LEFT JOIN categories cat ON cat.id = c.category_id
           WHERE e.user_id = ? AND e.status IN ('active','completed') ORDER BY e.enrolled_at DESC""", [user["id"]])
    if not enrolls:
        return ok([])
    tests = await db.query("SELECT id, course_id, title, pass_percent FROM tests WHERE course_id IN (?)", [[e["course_id"] for e in enrolls]])
    latest = await _latest_results(user["id"], [t["id"] for t in tests])
    out = []
    for e in enrolls:
        details = []
        for t in tests:
            if t["course_id"] != e["course_id"]:
                continue
            r = latest.get(t["id"])
            details.append({"test_id": t["id"], "test_title": t["title"], "pass_percent": t["pass_percent"],
                            "score": r["score"] if r else None, "passed": r["passed"] if r else None,
                            "submitted_at": r["submitted_at"] if r else None})
        done = [t for t in details if t["score"] is not None]
        out.append({
            "course_id": e["course_id"], "course_title": e["course_title"], "category_name": e["category_name"],
            "category_type": e["category_type"], "progress_percent": e["progress_percent"], "enroll_status": e["status"],
            "total_tests": len(details), "done_tests": len(done), "passed_tests": sum(1 for t in done if t["passed"]),
            "avg_score": js_round(sum(t["score"] for t in done) / len(done)) if done else None,
            "test_details": details,
        })
    return ok(out)


@router.get("/api/user/courses/{id}/completion")
async def completion(request: Request, id: str):
    user = _login(request)
    enroll = await db.query_one(
        """SELECT e.id, e.status, e.progress_percent, c.title AS course_title, cat.name AS category_name, u.name AS teacher_name
           FROM enrollments e JOIN courses c ON c.id = e.course_id LEFT JOIN categories cat ON cat.id = c.category_id
           LEFT JOIN users u ON u.id = c.teacher_id WHERE e.user_id=? AND e.course_id=?""", [user["id"], id])
    if not enroll:
        return err("Chưa đăng ký khóa này", 403)
    tests = await db.query(
        """SELECT t.title AS test_title, tr.score, tr.passed, tr.submitted_at
           FROM tests t
           LEFT JOIN (SELECT test_id, score, passed, submitted_at FROM test_results WHERE user_id=? ORDER BY submitted_at DESC) tr ON tr.test_id = t.id
           WHERE t.course_id=?
           GROUP BY t.id, t.title, tr.score, tr.passed, tr.submitted_at
           ORDER BY t.id""", [user["id"], id])
    done = [t for t in tests if t["score"] is not None]
    feedback = await db.query(
        """SELECT gf.content, gf.updated_at, u.name AS teacher_name, l.title AS lecture_title
           FROM teacher_feedback gf JOIN lectures l ON l.id = gf.lecture_id JOIN users u ON u.id = gf.teacher_id
           WHERE l.course_id=? AND gf.student_id=? ORDER BY gf.updated_at DESC""", [id, user["id"]])
    materials = await db.query(
        """SELECT m.filename, m.filepath, m.filesize, m.description, l.title AS lecture_title
           FROM materials m JOIN lectures l ON l.id = m.lecture_id WHERE l.course_id=? ORDER BY l.order_num, l.id, m.id""", [id])
    return ok({
        "course_title": enroll["course_title"], "category_name": enroll["category_name"], "teacher_name": enroll["teacher_name"],
        "enroll_status": enroll["status"], "progress_percent": enroll["progress_percent"],
        "avg_score": js_round(sum(t["score"] for t in done) / len(done)) if done else None,
        "tests_done": len(done), "tests_passed": sum(1 for t in done if t["passed"]), "tests_total": len(tests),
        "test_results": tests, "feedback": feedback, "materials": materials,
    })


async def learn_data(user: dict, id) -> dict:
    """Toàn bộ dữ liệu của một khóa đang học. Không có quyền vào khóa thì ném HTTPError 403."""
    enroll = await db.query_one("SELECT * FROM enrollments WHERE user_id=? AND course_id=?", [user["id"], id])
    if not enroll:
        raise HTTPError("Bạn chưa đăng ký khóa học này", 403)
    if enroll["status"] == "pending":
        raise HTTPError("Đăng ký của bạn đang chờ Admin phê duyệt", 403)
    if enroll["status"] == "rejected":
        raise HTTPError("Đăng ký của bạn đã bị từ chối", 403)
    course = await db.query_one(
        """SELECT c.*, cat.name AS category_name, cat.type AS category_type, u.name AS teacher_name
           FROM courses c LEFT JOIN categories cat ON cat.id = c.category_id LEFT JOIN users u ON u.id = c.teacher_id WHERE c.id = ?""", [id])
    lectures = await db.query("SELECT * FROM lectures WHERE course_id=? ORDER BY order_num, id", [id])
    tests = await db.query("SELECT id,lecture_id,title,duration_minutes,num_questions,pass_percent FROM tests WHERE course_id=?", [id])
    materials = await db.query("SELECT id,lecture_id,filename,filepath,filetype,filesize,description FROM materials WHERE course_id=?", [id])
    passed_ids = []
    if tests:
        rows = await db.query("SELECT DISTINCT test_id FROM test_results WHERE user_id=? AND test_id IN (?) AND passed=1",
                              [user["id"], [t["id"] for t in tests]])
        passed_ids = [r["test_id"] for r in rows]
    progress = []
    if lectures:
        progress = await db.query(
            "SELECT lecture_id, completed, watched_seconds, last_position FROM lecture_progress WHERE user_id=? AND lecture_id IN (?)",
            [user["id"], [l["id"] for l in lectures]])
    pct = await calc_progress(user["id"], id)
    if pct != enroll["progress_percent"]:
        await db.query("UPDATE enrollments SET progress_percent=? WHERE user_id=? AND course_id=?", [pct, user["id"], id])
        enroll["progress_percent"] = pct
    for l in lectures:
        l["due_at"] = week_due_at(enroll["activated_at"], l["week_number"], course["due_weekday"], course["due_time"])
    return {"course": course, "lectures": lectures, "tests": tests, "materials": materials, "enrollment": enroll,
            "passed_test_ids": passed_ids, "lecture_progress": progress, "video_complete_percent": VIDEO_COMPLETE_PERCENT}


@router.get("/api/user/courses/{id}")
async def learn_course(request: Request, id: str):
    return ok(await learn_data(_login(request), id))


@router.post("/api/user/lectures/{id}/complete")
async def complete(request: Request, id: str):
    user = security.role_required(request, "user")
    lec = await db.query_one("SELECT id, course_id, video_path FROM lectures WHERE id=?", [id])
    if not lec:
        return err("Không tìm thấy bài giảng", 404)
    if lec["video_path"]:
        return err(f"Cần xem ít nhất {VIDEO_COMPLETE_PERCENT}% video để hoàn thành bài giảng", 409)
    if not await db.query_one("SELECT id FROM enrollments WHERE user_id=? AND course_id=? AND status IN ('active','completed')",
                              [user["id"], lec["course_id"]]):
        return err("Chưa đăng ký", 403)
    return ok({"progress_percent": await complete_lecture(user["id"], id, lec["course_id"])})


@router.post("/api/user/lectures/{id}/progress")
async def video_progress(request: Request, id: str):
    """Ghi nhận các đoạn video đã xem. Body: { ranges: [[bắt đầu, kết thúc], ...], position, duration }."""
    user = security.role_required(request, "user")
    b = await body(request)
    lec = await db.query_one("SELECT id, course_id, video_path, video_duration FROM lectures WHERE id=?", [id])
    if not lec or not lec["video_path"]:
        return err("Bài giảng không có video", 404)
    if not await db.query_one("SELECT id FROM enrollments WHERE user_id=? AND course_id=? AND status IN ('active','completed')",
                              [user["id"], lec["course_id"]]):
        return err("Chưa đăng ký", 403)
    duration = lec["video_duration"]
    if not duration:
        d = parse_duration_seconds(b.get("duration"))
        if not d:
            return err("Thiếu thời lượng video")
        duration = d
        await db.query("UPDATE lectures SET video_duration=? WHERE id=? AND video_duration IS NULL", [d, lec["id"]])
    lp = await db.query_one("SELECT watched_ranges, watched_seconds, completed FROM lecture_progress WHERE user_id=? AND lecture_id=?",
                            [user["id"], lec["id"]])
    ranges = merge_ranges(sanitize_ranges(parse_json_array(lp and lp["watched_ranges"]), duration) + sanitize_ranges(b.get("ranges"), duration))
    watched = min(duration, sum(e - s for s, e in ranges))
    percent = js_round(watched / duration * 100)
    pos_n = js.number(b.get("position")) if "position" in b else float("nan")
    pos = js_round(pos_n) if math.isfinite(pos_n) else None
    position = pos if pos is not None and 0 <= pos <= duration else 0
    await db.query(
        """INSERT INTO lecture_progress (user_id, lecture_id, watched_ranges, watched_seconds, last_position, last_watched_at)
           VALUES (?,?,?,?,?,NOW())
           ON CONFLICT (user_id, lecture_id) DO UPDATE SET
             watched_ranges=EXCLUDED.watched_ranges, watched_seconds=EXCLUDED.watched_seconds,
             last_position=EXCLUDED.last_position, last_watched_at=NOW()""",
        [user["id"], lec["id"], json.dumps(ranges, separators=(",", ":")), watched, position])
    new_seconds = watched - ((lp and lp["watched_seconds"]) or 0)
    if new_seconds > 0:
        await db.query(
            """INSERT INTO learning_days (user_id, day, video_seconds) VALUES (?, CURRENT_DATE, ?)
               ON CONFLICT (user_id, day) DO UPDATE SET video_seconds = learning_days.video_seconds + EXCLUDED.video_seconds""",
            [user["id"], new_seconds])
    completed = bool(lp and lp["completed"])
    progress_percent = None
    if not completed and percent >= VIDEO_COMPLETE_PERCENT:
        progress_percent = await complete_lecture(user["id"], lec["id"], lec["course_id"])
        completed = True
    return ok({"watched_seconds": watched, "watched_percent": percent, "duration": duration, "completed": completed,
               "progress_percent": progress_percent})


# ── Làm bài ──────────────────────────────────────────────────
NO_QUESTIONS = {"course": "Bài kiểm tra chưa có câu hỏi", "admin": "Bài thi chưa có câu hỏi"}


def _test_taker(kind: str, request: Request) -> dict:
    if kind == "course":
        return security.role_required(request, "user")
    user = session.get(request).user
    if not user:
        raise HTTPError("Vui lòng đăng nhập để làm bài", 401)
    return user


async def test_info(kind: str, id: str, request: Request) -> dict:
    """Thông tin trước khi bắt đầu: số câu, thời gian, lượt đã dùng, lượt đang dở, kết quả gần nhất. Không làm được bài thì ném HTTPError."""
    user = _test_taker(kind, request)
    k = TEST_KINDS[kind]
    loaded = await load_takeable_test(kind, id, user)
    if "test" not in loaded:
        raise HTTPError(loaded["message"], loaded["status"], loaded.get("data"))
    await finalize_expired_attempts(user["id"])
    test = loaded["test"]
    count = await db.query_one(f"SELECT COUNT(*) AS questions, COUNT(DISTINCT section_id) AS sections FROM {k['questions']} WHERE {k['fk']}=?",
                               [test["id"]])
    if not count["questions"]:
        raise HTTPError(NO_QUESTIONS[kind], 422)
    last = await db.query_one(
        f"""SELECT r.id, r.score, r.passed, r.submitted_at, COALESCE(a.time_expired, 0) AS time_expired
            FROM {k['results']} r LEFT JOIN test_attempts a ON a.result_id=r.id AND a.{k['fk']}=r.{k['fk']}
            WHERE r.user_id=? AND r.{k['fk']}=? ORDER BY r.submitted_at DESC, r.id DESC LIMIT 1""", [user["id"], test["id"]])
    return {
        "test": test, "question_count": count["questions"], "section_count": count["sections"],
        "attempts": await attempt_summary(kind, test["id"], test["max_attempts"], user["id"]),
        "last_result": {**last, "passed": bool(last["passed"]), "time_expired": bool(last["time_expired"])} if last else None,
        "server_now": now_utc(),
    }


def _register_take(kind: str, base: str) -> None:
    k = TEST_KINDS[kind]

    async def info(request: Request, id: str):
        return ok(await test_info(kind, id, request))

    async def start(request: Request, id: str):
        """Bắt đầu lượt mới hoặc làm tiếp lượt đang dở."""
        user = _test_taker(kind, request)
        loaded = await load_takeable_test(kind, id, user)
        if "test" not in loaded:
            return err(loaded["message"], loaded["status"], loaded.get("data"))
        await finalize_expired_attempts(user["id"])
        test = loaded["test"]
        content = await load_test_content(kind, test["id"], False)
        if not content["questions"]:
            return err(NO_QUESTIONS[kind], 422)
        opened = await open_attempt(kind, test, user["id"], content["questions"])
        if opened.get("exhausted"):
            return err(f"Bạn đã dùng hết {test['max_attempts']} lượt làm bài này", 409, {"attempts_exhausted": True})
        attempt = opened["attempt"]
        shown = attempt_questions(content["questions"], attempt)
        return ok({
            "test": test,
            "sections": [s for s in content["sections"] if any(q["section_id"] == s["id"] for q in shown)],
            "questions": shown,
            "attempt": {"id": attempt["id"], "started_at": attempt["started_at"], "deadline_at": attempt["deadline_at"],
                        "resumed": opened["resumed"], "answers": parse_json_object(attempt["answers"]),
                        "audio_plays": parse_json_object(attempt["audio_plays"])},
            "attempts": await attempt_summary(kind, test["id"], test["max_attempts"], user["id"]),
            "server_now": now_utc(),
        }, 200 if opened["resumed"] else 201)

    async def submit(request: Request, id: str):
        """Nộp bài. Body: { attempt_id, answers: { "id câu": "A" | "TRUE" | "chữ điền" } }."""
        user = _test_taker(kind, request)
        b = await body(request)
        answers, attempt_id = b.get("answers"), b.get("attempt_id")
        if not isinstance(answers, dict):
            return err("Dữ liệu không hợp lệ")
        if not re.fullmatch(r"\d+", id):
            return err("Không tìm thấy bài thi", 404)
        attempt = await db.query_one(f"SELECT * FROM test_attempts WHERE user_id=? AND {k['fk']}=? AND submitted_at IS NULL", [user["id"], id])
        if not attempt or (js.truthy(attempt_id) and js.number(attempt_id) != attempt["id"]):
            return err("Lượt làm bài này đã được nộp hoặc chưa bắt đầu. Hãy tải lại trang để xem kết quả", 409, {"not_open": True})
        result = await finish_attempt(attempt, sanitize_attempt_answers(answers, attempt))
        if not result:
            return err("Lượt làm bài này đã được nộp", 409, {"not_open": True})
        t = await db.query_one(f"SELECT max_attempts FROM {k['tests']} WHERE id=?", [result["test_id"]])
        return ok({**result, "attempts": await attempt_summary(kind, result["test_id"], t and t["max_attempts"], user["id"])})

    router.add_api_route(f"{base}/{{id}}", info, methods=["GET"])
    router.add_api_route(f"{base}/{{id}}/start", start, methods=["POST"])
    router.add_api_route(f"{base}/{{id}}/submit", submit, methods=["POST"])


_register_take("course", "/api/user/tests")
_register_take("admin", "/api/user/admin-tests")


@router.put("/api/user/attempts/{id}")
async def autosave(request: Request, id: str):
    """Tự lưu trong lúc làm bài. Body: { answers, audio_plays: { "id phần nghe": số lượt đã nghe } }."""
    user = security.auth_required(request)
    if not re.fullmatch(r"\d+", id):
        return err("Không tìm thấy lượt làm bài", 404)
    attempt = await db.query_one("SELECT * FROM test_attempts WHERE id=? AND user_id=?", [id, user["id"]])
    if not attempt:
        return err("Không tìm thấy lượt làm bài", 404)
    if attempt["submitted_at"]:
        return err("Bài đã được nộp", 409, {"submitted": True})
    if attempt_expired(attempt):
        return err("Đã hết giờ làm bài", 409, {"expired": True})
    b = await body(request)
    plays = parse_json_object(attempt["audio_plays"])
    incoming = b.get("audio_plays") if isinstance(b.get("audio_plays"), (dict, list)) else {}
    for sid, count in (incoming.items() if isinstance(incoming, dict) else enumerate(incoming)):
        sid = str(sid)
        if re.fullmatch(r"\d+", sid) and js.is_integer(count) and 0 <= count <= 50:
            plays[sid] = max(plays.get(sid) or 0, int(count))
    plays = js.obj(plays)
    saved = await db.query(
        "UPDATE test_attempts SET answers=?, audio_plays=?, saved_at=NOW() WHERE id=? AND submitted_at IS NULL RETURNING saved_at",
        [json.dumps(sanitize_attempt_answers(b.get("answers"), attempt), ensure_ascii=False, separators=(",", ":")),
         json.dumps(plays, separators=(",", ":")), attempt["id"]])
    if not saved.affected_rows:
        return err("Bài đã được nộp", 409, {"submitted": True})
    return ok({"saved_at": saved.rows[0]["saved_at"], "audio_plays": plays, "server_now": now_utc()})
