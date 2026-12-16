"""Giảng viên: khóa học, bài giảng, video, tài liệu, bài kiểm tra, nhận xét, học viên, kết quả, thống kê
(server.js dòng 2200–2946, 5566–5668)."""
from __future__ import annotations

import math
import re
import sys

from fastapi import APIRouter, Request

from .. import db, mailer, security, session
from .. import jsutil as js
from ..courses import (COURSE_PENDING_MESSAGE, MISSING, TEST_SETTING_DEFAULTS, block_while_pending, category_exists,
                       course_info_input, course_outline, parse_week_number, section_audio_files, test_settings_input)
from ..files import (AUDIO_EXTS, AUDIO_MAX_MB, MATERIAL_DIR, MATERIAL_MAX_MB, VIDEO_DIR, VIDEO_EXTS, VIDEO_MAX_MB,
                     fix_upload_name, get_file, media_file, now_ms, rand36, receive_media, remove_audio_file, remove_material_file,
                     remove_video_file, safe_ext, save_upload)
from ..materials import start_material_extraction
from ..http import body, err, ok, site_origin
from ..learning import js_round, parse_duration_seconds
from ..notify import notify, notify_admins

router = APIRouter()


# ── Khóa học ─────────────────────────────────────────────────
@router.get("/api/gv/courses")
async def list_courses(request: Request):
    user = security.role_required(request, ["gv", "admin"])
    return ok(await db.query("""
        SELECT c.*, cat.name AS category_name, cat.type AS category_type,
          (SELECT COUNT(*) FROM enrollments WHERE course_id=c.id) AS student_count,
          (SELECT COUNT(*) FROM lectures   WHERE course_id=c.id) AS lecture_count,
          (SELECT COUNT(*) FROM materials  WHERE course_id=c.id) AS material_count,
          (SELECT COUNT(*) FROM tests      WHERE course_id=c.id) AS test_count,
          (SELECT ROUND(AVG(rating)::numeric, 1) FROM course_reviews WHERE course_id=c.id AND hidden=0) AS avg_rating,
          (SELECT COUNT(*) FROM course_reviews WHERE course_id=c.id AND hidden=0) AS rating_count
        FROM courses c LEFT JOIN categories cat ON cat.id=c.category_id
        WHERE c.teacher_id=? ORDER BY c.created_at DESC""", [user["id"]]))


@router.post("/api/gv/courses")
async def create_course(request: Request):
    """Tạo bản nháp; học viên chưa thấy cho tới khi admin duyệt."""
    user = security.role_required(request, "gv")
    info = course_info_input(await body(request), None)
    if "error" in info:
        return err(info["error"])
    if info.get("category_id") and not await category_exists(info["category_id"]):
        return err("Danh mục không tồn tại")
    r = await db.query(
        """INSERT INTO courses (teacher_id,category_id,title,description,objectives,price,band_from,band_to,level,status)
           VALUES (?,?,?,?,?,?,?,?,?,'draft') RETURNING id""",
        [user["id"], info.get("category_id"), info["title"], info.get("description"), info.get("objectives"), info.get("price", 0),
         info.get("band_from", ""), info.get("band_to", ""), info.get("level", "Cơ bản")])
    return ok({"id": r.insert_id, "status": "draft"}, 201)


@router.put("/api/gv/courses/{id}")
async def update_course(request: Request, id: str):
    user = security.role_required(request, "gv")
    if not re.fullmatch(r"\d+", id):
        return err("Không tìm thấy khóa học", 404)
    course = await db.query_one("SELECT * FROM courses WHERE id=? AND teacher_id=?", [id, user["id"]])
    if not course:
        return err("Không tìm thấy khóa học", 404)
    if course["status"] == "pending":
        return err(COURSE_PENDING_MESSAGE, 409)
    info = course_info_input(await body(request), course)
    if "error" in info:
        return err(info["error"])
    if course["status"] in ("active", "locked"):
        if "price" in info and info["price"] != float(course["price"] or 0):
            return err("Khóa học đã được duyệt nên không tự đổi học phí được. Hãy liên hệ admin.", 409)
        if "category_id" in info and info["category_id"] != course["category_id"]:
            return err("Khóa học đã được duyệt nên không tự đổi danh mục được. Hãy liên hệ admin.", 409)
    if info.get("category_id") and not await category_exists(info["category_id"]):
        return err("Danh mục không tồn tại")
    if info:
        await db.query(f"UPDATE courses SET {', '.join(f'{f}=?' for f in info)} WHERE id=?", [*info.values(), course["id"]])
    return ok()


@router.delete("/api/gv/courses/{id}")
async def delete_course(request: Request, id: str):
    """Chỉ xóa được khóa chưa có ai đăng ký hoặc thanh toán."""
    user = security.role_required(request, "gv")
    if not re.fullmatch(r"\d+", id):
        return err("Không tìm thấy khóa học", 404)
    course = await db.query_one(
        """SELECT c.id,
                  EXISTS (SELECT 1 FROM enrollments e WHERE e.course_id=c.id) OR EXISTS (SELECT 1 FROM payments p WHERE p.course_id=c.id) AS used
           FROM courses c WHERE c.id=? AND c.teacher_id=?""", [id, user["id"]])
    if not course:
        return err("Không tìm thấy khóa học", 404)
    if course["used"]:
        return err("Khóa học đã có học viên đăng ký nên không xóa được. Hãy liên hệ admin nếu cần ngừng khóa học.", 409)
    videos = await db.query("SELECT video_path FROM lectures WHERE course_id=? AND video_path IS NOT NULL", [course["id"]])
    materials = await db.query("SELECT filepath FROM materials WHERE course_id=?", [course["id"]])
    audio = await section_audio_files("test_id IN (SELECT id FROM tests WHERE course_id=?)", [course["id"]])
    await db.query("DELETE FROM courses WHERE id=?", [course["id"]])
    for v in videos:
        remove_video_file(v["video_path"])
    for a in audio:
        remove_audio_file(a)
    for m in materials:
        remove_material_file(m["filepath"])
    return ok()


@router.get("/api/gv/courses/{id}/outline")
async def outline(request: Request, id: str):
    user = security.role_required(request, "gv")
    data = await course_outline(id)
    if not data or data["course"]["teacher_id"] != user["id"]:
        return err("Không tìm thấy khóa học", 404)
    return ok(data)


@router.post("/api/gv/courses/{id}/submit")
async def submit_course(request: Request, id: str):
    user = security.role_required(request, "gv")
    data = await course_outline(id)
    if not data or data["course"]["teacher_id"] != user["id"]:
        return err("Không tìm thấy khóa học", 404)
    course, checklist, stats = data["course"], data["checklist"], data["stats"]
    if course["status"] == "pending":
        return err("Khóa học đã được gửi và đang chờ duyệt", 409)
    if course["status"] == "active":
        return err("Khóa học đã được duyệt rồi", 409)
    if course["status"] == "locked":
        return err("Khóa học đang bị admin tạm khóa", 409)
    if not checklist["ready"]:
        return err("Khóa học chưa đủ nội dung để gửi duyệt", 422, {"checklist": checklist})
    r = await db.query("UPDATE courses SET status='pending', submitted_at=NOW() WHERE id=? AND status IN ('draft','rejected')", [course["id"]])
    if not r.affected_rows:
        return err("Trạng thái khóa học vừa thay đổi, hãy tải lại trang", 409)
    await notify_admins(
        type="course_submitted", title=f"Khóa học chờ duyệt: {course['title']}",
        body=f"Giảng viên {user['name']} gửi khóa học gồm {stats['lectures']} bài giảng, {stats['materials']} tài liệu và {stats['tests']} bài kiểm tra.",
        link=f"dashboard-admin.html#approve-{course['id']}")
    return ok({"status": "pending"})


@router.post("/api/gv/courses/{id}/withdraw")
async def withdraw_course(request: Request, id: str):
    user = security.role_required(request, "gv")
    if not re.fullmatch(r"\d+", id):
        return err("Không tìm thấy khóa học", 404)
    r = await db.query("UPDATE courses SET status='draft' WHERE id=? AND teacher_id=? AND status='pending'", [id, user["id"]])
    if not r.affected_rows:
        return err("Khóa học không ở trạng thái chờ duyệt", 409)
    return ok({"status": "draft"})


@router.put("/api/gv/courses/{id}/schedule")
async def set_schedule(request: Request, id: str):
    """Hạn nộp bài hằng tuần: { due_weekday: 1–7, due_time: "HH:MM" }; null cả hai để bỏ."""
    user = security.role_required(request, "gv")
    b = await body(request)
    due_weekday, due_time = b.get("due_weekday"), b.get("due_time")
    off = due_weekday is None and not js.truthy(due_time)
    weekday = js.number(due_weekday) if "due_weekday" in b else float("nan")
    if not off and not (math.isfinite(weekday) and weekday.is_integer() and 1 <= weekday <= 7):
        return err("Chọn thứ trong tuần")
    if not off and not re.fullmatch(r"([01]\d|2[0-3]):[0-5]\d", js.string(due_time or "")):
        return err("Giờ hạn nộp không hợp lệ (HH:MM)")
    await block_while_pending("course", id, user["id"])
    r = await db.query("UPDATE courses SET due_weekday=?, due_time=? WHERE id=? AND teacher_id=?",
                       [None if off else int(weekday), None if off else due_time, id, user["id"]])
    if not r.affected_rows:
        return err("Không tìm thấy khóa học", 404)
    return ok()


@router.get("/api/gv/courses/{id}/lectures")
async def course_lectures(request: Request, id: str):
    user = security.role_required(request, "gv")
    if not await db.query_one("SELECT id FROM courses WHERE id=? AND teacher_id=?", [id, user["id"]]):
        return err("Không có quyền", 403)
    return ok(await db.query("SELECT id,title FROM lectures WHERE course_id=? ORDER BY order_num,id", [id]))


# ── Bài giảng ────────────────────────────────────────────────
@router.get("/api/gv/lectures")
async def list_lectures(request: Request, course_id: str | None = None):
    user = security.role_required(request, "gv")
    q = "SELECT l.*,c.title AS course_title FROM lectures l JOIN courses c ON c.id=l.course_id WHERE c.teacher_id=?"
    p = [user["id"]]
    if course_id:
        q += " AND l.course_id=?"
        p.append(course_id)
    return ok(await db.query(q + " ORDER BY l.order_num,l.id", p))


@router.post("/api/gv/lectures")
async def create_lecture(request: Request):
    user = security.role_required(request, "gv")
    b = await body(request)
    if not js.truthy(b.get("course_id")) or not js.truthy(b.get("title")):
        return err("Thiếu course_id hoặc tiêu đề")
    week = parse_week_number(b.get("week_number"))
    if week is MISSING:
        return err("Tuần phải từ 1 đến 52")
    c = await db.query_one("SELECT id, status FROM courses WHERE id=? AND teacher_id=?", [b["course_id"], user["id"]])
    if not c:
        return err("Khóa học không tồn tại hoặc bạn không có quyền", 403)
    if c["status"] == "pending":
        return err(COURSE_PENDING_MESSAGE, 409)
    r = await db.query(
        "INSERT INTO lectures (course_id,title,skill,duration_minutes,order_num,description,week_number) VALUES (?,?,?,?,?,?,?) RETURNING id",
        [b["course_id"], b["title"], b.get("skill") or "Listening", js.or_none(b.get("duration_minutes")), b.get("order_num") or 0,
         js.or_none(b.get("description")), week])
    return ok({"id": r.insert_id}, 201)


@router.put("/api/gv/lectures/{id}")
async def update_lecture(request: Request, id: str):
    user = security.role_required(request, "gv")
    b = await body(request)
    await block_while_pending("lecture", id, user["id"])
    await db.query(
        """UPDATE lectures l SET title=?,duration_minutes=?,order_num=?,description=?
           FROM courses c WHERE c.id=l.course_id AND l.id=? AND c.teacher_id=?""",
        [b.get("title"), js.or_none(b.get("duration_minutes")), b.get("order_num") or 0, js.or_none(b.get("description")), id, user["id"]])
    return ok()


@router.delete("/api/gv/lectures/{id}")
async def delete_lecture(request: Request, id: str):
    user = security.role_required(request, "gv")
    await block_while_pending("lecture", id, user["id"])
    lec = await db.query_one("SELECT l.video_path FROM lectures l JOIN courses c ON c.id=l.course_id WHERE l.id=? AND c.teacher_id=?", [id, user["id"]])
    await db.query("DELETE FROM lectures l USING courses c WHERE c.id=l.course_id AND l.id=? AND c.teacher_id=?", [id, user["id"]])
    remove_video_file(lec and lec["video_path"])
    return ok()


@router.put("/api/gv/lectures/{id}/week")
async def set_lecture_week(request: Request, id: str):
    user = security.role_required(request, "gv")
    week = parse_week_number((await body(request)).get("week_number"))
    if week is MISSING:
        return err("Tuần phải từ 1 đến 52")
    await block_while_pending("lecture", id, user["id"])
    r = await db.query("UPDATE lectures l SET week_number=? FROM courses c WHERE c.id=l.course_id AND l.id=? AND c.teacher_id=?",
                       [week, id, user["id"]])
    if not r.affected_rows:
        return err("Không tìm thấy bài giảng", 404)
    return ok()


@router.get("/api/media-config")
async def media_config(request: Request):
    security.role_required(request, ["gv", "admin"])
    return ok({"video": {"max_mb": VIDEO_MAX_MB, "extensions": VIDEO_EXTS},
               "audio": {"max_mb": AUDIO_MAX_MB, "extensions": AUDIO_EXTS}})


async def _own_lecture(request: Request, id: str) -> dict:
    """GV sở hữu bài giảng (kiểm tra trước khi nhận file)."""
    user = security.role_required(request, "gv")
    lec = await db.query_one(
        "SELECT l.id, l.video_path, c.status FROM lectures l JOIN courses c ON c.id=l.course_id WHERE l.id=? AND c.teacher_id=?",
        [id, user["id"]])
    if not lec:
        raise_err = err("Không tìm thấy bài giảng hoặc bạn không có quyền", 404)
        raise _Return(raise_err)
    if lec["status"] == "pending":
        raise _Return(err(COURSE_PENDING_MESSAGE, 409))
    return lec


class _Return(Exception):
    def __init__(self, response):
        self.response = response


@router.post("/api/gv/lectures/{id}/video")
async def upload_video(request: Request, id: str):
    """Form-data: video=<file>, duration_seconds."""
    try:
        lec = await _own_lecture(request, id)
    except _Return as r:
        return r.response
    received = await receive_media(request, field="video", directory=VIDEO_DIR, exts=VIDEO_EXTS, max_mb=VIDEO_MAX_MB,
                                   label="video", prefix=f"lec{id}")
    if not received:
        return err("Chưa chọn file video")
    name, size = received
    duration = parse_duration_seconds((await body(request)).get("duration_seconds"))
    try:
        await db.query(
            """UPDATE lectures SET video_path=?, video_size=?, video_duration=?, duration_minutes=COALESCE(?, duration_minutes)
               WHERE id=?""", [name, size, duration, math.ceil(duration / 60) if duration else None, lec["id"]])
    except Exception:
        remove_video_file(name)
        raise
    remove_video_file(lec["video_path"])
    return ok({"video_size": size, "video_duration": duration}, 201)


@router.delete("/api/gv/lectures/{id}/video")
async def delete_video(request: Request, id: str):
    try:
        lec = await _own_lecture(request, id)
    except _Return as r:
        return r.response
    await db.query("UPDATE lectures SET video_path=NULL, video_size=NULL, video_duration=NULL WHERE id=?", [lec["id"]])
    remove_video_file(lec["video_path"])
    return ok()


@router.get("/api/lectures/{id}/video")
async def stream_video(request: Request, id: str):
    """Phát video (hỗ trợ HTTP Range). Admin; GV dạy khóa; học viên đã được duyệt."""
    user = security.auth_required(request)
    lec = await db.query_one("SELECT l.video_path, l.course_id, c.teacher_id FROM lectures l JOIN courses c ON c.id=l.course_id WHERE l.id=?", [id])
    if not lec or not lec["video_path"]:
        return err("Bài giảng chưa có video", 404)
    allowed = user["role"] == "admin" or (user["role"] == "gv" and lec["teacher_id"] == user["id"])
    if not allowed and user["role"] == "user":
        allowed = bool(await db.query_one(
            "SELECT id FROM enrollments WHERE user_id=? AND course_id=? AND status IN ('active','completed')", [user["id"], lec["course_id"]]))
    if not allowed:
        return err("Bạn không có quyền xem video này", 403)
    return media_file(VIDEO_DIR, lec["video_path"])


# ── Tài liệu ─────────────────────────────────────────────────
@router.get("/api/gv/materials")
async def list_materials(request: Request, course_id: str | None = None):
    user = security.role_required(request, "gv")
    q = """SELECT m.*,c.title AS course_title,l.title AS lecture_title FROM materials m JOIN courses c ON c.id=m.course_id
           LEFT JOIN lectures l ON l.id=m.lecture_id WHERE c.teacher_id=?"""
    p = [user["id"]]
    if course_id:
        q += " AND m.course_id=?"
        p.append(course_id)
    return ok(await db.query(q + " ORDER BY m.created_at DESC", p))


@router.post("/api/gv/materials")
async def upload_material(request: Request):
    """Form-data: file, course_id, lecture_id, description."""
    file = await get_file(request, "file")
    saved_name = None
    if file:
        saved_name = f"{now_ms()}_{rand36()}{safe_ext(file.filename)}"
        await save_upload(file, MATERIAL_DIR, saved_name, MATERIAL_MAX_MB, "tài liệu")
    try:
        user = security.role_required(request, "gv")
    except Exception:
        remove_material_file(saved_name)
        raise
    b = await body(request)

    def discard(message, status=400):
        remove_material_file(saved_name)
        return err(message, status)
    if not js.truthy(b.get("course_id")) or not file:
        return discard("Thiếu thông tin hoặc file")
    try:
        c = await db.query_one("SELECT id, status FROM courses WHERE id=? AND teacher_id=?", [b["course_id"], user["id"]])
        if not c:
            return discard("Không có quyền", 403)
        if c["status"] == "pending":
            return discard(COURSE_PENDING_MESSAGE, 409)
        if js.truthy(b.get("lecture_id")):
            if not await db.query_one("SELECT id FROM lectures WHERE id=? AND course_id=?", [b["lecture_id"], c["id"]]):
                return discard("Bài giảng không thuộc khóa học này")
        size = (MATERIAL_DIR / saved_name).stat().st_size
        r = await db.query(
            "INSERT INTO materials (course_id,lecture_id,teacher_id,filename,filepath,filetype,filesize,description) VALUES (?,?,?,?,?,?,?,?) RETURNING id",
            [b["course_id"], js.or_none(b.get("lecture_id")), user["id"], fix_upload_name(file.filename), "uploads/materials/" + saved_name,
             file.content_type or "application/octet-stream", size, js.or_none(b.get("description"))])
    except Exception as e:  # noqa: BLE001
        print(e, file=sys.stderr, flush=True)
        return discard("Lỗi hệ thống", 500)
    start_material_extraction(r.insert_id)
    return ok({"id": r.insert_id}, 201)


@router.delete("/api/gv/materials/{id}")
async def delete_material(request: Request, id: str):
    user = security.role_required(request, "gv")
    await block_while_pending("material", id, user["id"])
    m = await db.query_one("SELECT m.filepath FROM materials m JOIN courses c ON c.id=m.course_id WHERE m.id=? AND c.teacher_id=?", [id, user["id"]])
    if not m:
        return err("Không tìm thấy", 404)
    remove_material_file(m["filepath"])
    await db.query("DELETE FROM materials WHERE id=?", [id])
    return ok()


# ── Bài kiểm tra ─────────────────────────────────────────────
@router.get("/api/gv/tests")
async def list_tests(request: Request, course_id: str | None = None, with_questions: str | None = None):
    user = security.role_required(request, "gv")
    q = """SELECT t.*,c.title AS course_title,l.title AS lecture_title,(SELECT COUNT(*) FROM questions WHERE test_id=t.id) AS question_count
           FROM tests t JOIN courses c ON c.id=t.course_id LEFT JOIN lectures l ON l.id=t.lecture_id WHERE c.teacher_id=?"""
    p = [user["id"]]
    if course_id:
        q += " AND t.course_id=?"
        p.append(course_id)
    tests = await db.query(q + " ORDER BY t.created_at DESC", p)
    if with_questions == "1":
        for t in tests:
            t["questions"] = await db.query("SELECT * FROM questions WHERE test_id=? ORDER BY order_num,id", [t["id"]])
    return ok(tests)


@router.post("/api/gv/tests")
async def create_test(request: Request):
    user = security.role_required(request, "gv")
    b = await body(request)
    if not js.truthy(b.get("course_id")) or not js.truthy(b.get("title")):
        return err("Thiếu thông tin")
    s = test_settings_input(b, {**TEST_SETTING_DEFAULTS, "duration_minutes": 30})
    if "error" in s:
        return err(s["error"])
    c = await db.query_one("SELECT id, status FROM courses WHERE id=? AND teacher_id=?", [b["course_id"], user["id"]])
    if not c:
        return err("Không có quyền", 403)
    if c["status"] == "pending":
        return err(COURSE_PENDING_MESSAGE, 409)
    r = await db.query(
        """INSERT INTO tests (course_id,lecture_id,title,duration_minutes,num_questions,pass_percent,max_attempts,shuffle_questions,shuffle_options)
           VALUES (?,?,?,?,?,?,?,?,?) RETURNING id""",
        [b["course_id"], js.or_none(b.get("lecture_id")), b["title"], s["duration_minutes"], b.get("num_questions") or 20,
         s["pass_percent"], s["max_attempts"], s["shuffle_questions"], s["shuffle_options"]])
    return ok({"id": r.insert_id}, 201)


@router.put("/api/gv/tests/{id}")
async def update_test(request: Request, id: str):
    user = security.role_required(request, "gv")
    b = await body(request)
    current = await db.query_one(
        "SELECT t.*, c.status AS course_status FROM tests t JOIN courses c ON c.id=t.course_id WHERE t.id=? AND c.teacher_id=?", [id, user["id"]])
    if not current:
        return err("Không tìm thấy bài kiểm tra", 404)
    if current["course_status"] == "pending":
        return err(COURSE_PENDING_MESSAGE, 409)
    s = test_settings_input(b, current)
    if "error" in s:
        return err(s["error"])
    title = js.string(b["title"] if b.get("title") is not None else current["title"]).strip()
    if not title:
        return err("Thiếu tên bài kiểm tra")
    await db.query(
        "UPDATE tests SET title=?, duration_minutes=?, pass_percent=?, max_attempts=?, shuffle_questions=?, shuffle_options=? WHERE id=?",
        [title, s["duration_minutes"], s["pass_percent"], s["max_attempts"], s["shuffle_questions"], s["shuffle_options"], current["id"]])
    return ok()


@router.delete("/api/gv/tests/{id}")
async def delete_test(request: Request, id: str):
    user = security.role_required(request, "gv")
    await block_while_pending("test", id, user["id"])
    audio = await section_audio_files(
        "test_id IN (SELECT t.id FROM tests t JOIN courses c ON c.id=t.course_id WHERE t.id=? AND c.teacher_id=?)", [id, user["id"]])
    await db.query("DELETE FROM tests t USING courses c WHERE c.id=t.course_id AND t.id=? AND c.teacher_id=?", [id, user["id"]])
    for a in audio:
        remove_audio_file(a)
    return ok()


@router.get("/api/gv/tests/{id}/questions")
async def list_test_questions(request: Request, id: str):
    user = security.role_required(request, "gv")
    if not await db.query_one("SELECT t.id FROM tests t JOIN courses c ON c.id=t.course_id WHERE t.id=? AND c.teacher_id=?", [id, user["id"]]):
        return err("Không có quyền", 403)
    return ok(await db.query("SELECT * FROM questions WHERE test_id=? ORDER BY order_num,id", [id]))


@router.delete("/api/gv/tests/{id}/questions")
async def clear_test_questions(request: Request, id: str):
    user = security.role_required(request, "gv")
    if not await db.query_one("SELECT t.id FROM tests t JOIN courses c ON c.id=t.course_id WHERE t.id=? AND c.teacher_id=?", [id, user["id"]]):
        return err("Không có quyền", 403)
    await block_while_pending("test", id, user["id"])
    audio = await section_audio_files("test_id=?", [id])
    await db.query("DELETE FROM test_sections WHERE test_id=?", [id])
    await db.query("DELETE FROM questions WHERE test_id=?", [id])
    await db.query("UPDATE tests SET num_questions=0 WHERE id=?", [id])
    for a in audio:
        remove_audio_file(a)
    return ok()


# ── Nhận xét học viên ────────────────────────────────────────
async def notify_teacher_feedback(feedback_id) -> None:
    if not feedback_id:
        return
    fb = await db.query_one(
        """SELECT tf.student_id, tf.course_id, tf.lecture_id, tf.content, u.name AS teacher_name, l.title AS lecture_title
           FROM teacher_feedback tf JOIN users u ON u.id = tf.teacher_id JOIN lectures l ON l.id = tf.lecture_id
           WHERE tf.id = ?""", [feedback_id])
    if not fb:
        return
    await notify(fb["student_id"], type="teacher_feedback", title=f"Giảng viên {fb['teacher_name']} đã nhận xét bài \"{fb['lecture_title']}\"",
                 body=fb["content"][:140] + "…" if len(fb["content"]) > 140 else fb["content"],
                 link=f"course-learn.html?id={fb['course_id']}&lecture={fb['lecture_id']}")


@router.get("/api/gv/feedback")
async def list_feedback(request: Request):
    user = security.role_required(request, "gv")
    return ok(await db.query(
        """SELECT tf.*, u.name AS student_name, u.email AS student_email, c.title AS course_title, l.title AS lecture_title
           FROM teacher_feedback tf
           JOIN users u ON u.id = tf.student_id JOIN courses c ON c.id = tf.course_id JOIN lectures l ON l.id = tf.lecture_id
           WHERE tf.teacher_id = ? ORDER BY tf.updated_at DESC""", [user["id"]]))


@router.post("/api/gv/feedback")
async def create_feedback(request: Request):
    user = security.role_required(request, "gv")
    b = await body(request)
    content = b.get("content")
    if not all(js.truthy(b.get(k)) for k in ("student_id", "course_id", "lecture_id")) or not (isinstance(content, str) and content.strip()):
        return err("Thiếu thông tin")
    enroll = await db.query_one(
        """SELECT e.id FROM enrollments e JOIN courses c ON c.id=e.course_id WHERE e.user_id=? AND e.course_id=? AND c.teacher_id=?""",
        [b["student_id"], b["course_id"], user["id"]])
    if not enroll:
        return err("Học sinh không thuộc khóa học của bạn", 403)
    r = await db.query(
        """INSERT INTO teacher_feedback (teacher_id, student_id, course_id, lecture_id, content) VALUES (?,?,?,?,?)
           ON CONFLICT (teacher_id, student_id, lecture_id) DO UPDATE SET content=EXCLUDED.content, updated_at=CURRENT_TIMESTAMP
           RETURNING id""", [user["id"], b["student_id"], b["course_id"], b["lecture_id"], content.strip()])
    await notify_teacher_feedback(r.insert_id)
    return ok({"id": r.insert_id or None}, 201)


@router.put("/api/gv/feedback/{id}")
async def update_feedback(request: Request, id: str):
    user = security.role_required(request, "gv")
    content = (await body(request)).get("content")
    if not (isinstance(content, str) and content.strip()):
        return err("Nội dung không được để trống")
    r = await db.query("UPDATE teacher_feedback SET content=? WHERE id=? AND teacher_id=?", [content.strip(), id, user["id"]])
    if not r.affected_rows:
        return err("Không tìm thấy", 404)
    await notify_teacher_feedback(id)
    return ok()


@router.delete("/api/gv/feedback/{id}")
async def delete_feedback(request: Request, id: str):
    user = security.role_required(request, "gv")
    await db.query("DELETE FROM teacher_feedback WHERE id=? AND teacher_id=?", [id, user["id"]])
    return ok()


async def feedback_data(user_id: int, course_id) -> list:
    """Nhận xét của giảng viên cho một học viên trong khóa."""
    return await db.query(
        """SELECT tf.id, tf.lecture_id, tf.content, tf.updated_at, u.name AS teacher_name
           FROM teacher_feedback tf JOIN users u ON u.id = tf.teacher_id
           WHERE tf.course_id=? AND tf.student_id=? ORDER BY tf.lecture_id""", [course_id, user_id])


@router.get("/api/user/courses/{id}/feedback")
async def my_feedback(request: Request, id: str):
    user = session.get(request).user
    if not user:
        return err("Chưa đăng nhập", 401)
    return ok(await feedback_data(user["id"], id))


# ── Học viên ─────────────────────────────────────────────────
async def send_completion_email(user_id, course_id, teacher: dict, origin: str) -> None:
    """Email chúc mừng hoàn thành khóa học kèm vài con số của cả khóa."""
    student = await db.query_one("SELECT name, email FROM users WHERE id=? AND deleted_at IS NULL", [user_id])
    if not student or not student["email"]:
        return
    course = await db.query_one("SELECT title FROM courses WHERE id=?", [course_id])
    lectures = (await db.query_one("SELECT COUNT(*) AS lectures FROM lectures WHERE course_id=?", [course_id]))["lectures"]
    best = await db.query(
        """SELECT MAX(r.score) AS best, BOOL_OR(r.passed=1) AS passed
           FROM test_results r JOIN tests t ON t.id=r.test_id WHERE r.user_id=? AND t.course_id=? GROUP BY r.test_id""", [user_id, course_id])
    await mailer.send_course_completed(student["email"], student["name"], {
        "course_title": course["title"], "teacher_name": teacher["name"], "lectures": lectures,
        "tests_passed": sum(1 for b in best if b["passed"]) if best else None,
        "avg_score": js_round(sum(float(b["best"]) for b in best) / len(best)) if best else None,
        "results_link": f"{origin}/pages/results.html",
        "review_link": f"{origin}/pages/course-detail.html?id={course_id}#reviews",
    })


@router.post("/api/gv/enrollments/complete")
async def complete_enrollment(request: Request):
    gv = security.role_required(request, "gv")
    b = await body(request)
    user_id, course_id = b.get("user_id"), b.get("course_id")
    if not js.truthy(user_id) or not js.truthy(course_id):
        return err("Thiếu tham số")
    if not await db.query_one("SELECT id FROM courses WHERE id=? AND teacher_id=?", [course_id, gv["id"]]):
        return err("Không có quyền", 403)
    enroll = await db.query_one("SELECT id, progress_percent FROM enrollments WHERE user_id=? AND course_id=? AND status='active'", [user_id, course_id])
    if not enroll:
        return err("Không tìm thấy đăng ký active")
    if enroll["progress_percent"] < 100:
        return err("Học viên chưa hoàn thành 100%")
    await db.query("UPDATE enrollments SET status='completed' WHERE id=?", [enroll["id"]])
    course = await db.query_one("SELECT title FROM courses WHERE id=?", [course_id])
    await notify(user_id, type="course_completed", title=f"Chúc mừng bạn đã hoàn thành khóa {course['title']}!",
                 body="Giảng viên đã xác nhận bạn hoàn thành khóa học. Xem lại kết quả học tập của bạn.",
                 link="results.html", dedupe_key=f"course_completed:{enroll['id']}")
    mailer.send_later(send_completion_email(user_id, course_id, gv, site_origin(request)),
                      "Không gửi được email chúc mừng hoàn thành khóa học")
    return ok({"message": "Đã xác nhận hoàn thành"})


@router.get("/api/gv/students")
async def list_students(request: Request, course_id: str | None = None):
    user = security.role_required(request, "gv")
    q = """SELECT u.id, u.name, u.email, u.phone, c.id AS course_id, c.title AS course_title,
                  e.status AS enroll_status, e.progress_percent, e.enrolled_at
           FROM enrollments e JOIN users u ON u.id = e.user_id JOIN courses c ON c.id = e.course_id
           WHERE c.teacher_id = ?"""
    p = [user["id"]]
    if course_id:
        q += " AND c.id=?"
        p.append(course_id)
    return ok(await db.query(q + " ORDER BY e.enrolled_at DESC", p))


@router.get("/api/gv/results")
async def list_results(request: Request):
    user = security.role_required(request, "gv")
    return ok(await db.query(
        """SELECT u.name AS student_name, u.email AS student_email, t.title AS test_title, c.id AS course_id, c.title AS course_title,
                  tr.score, tr.passed, tr.submitted_at, tr.due_at, tr.is_late
           FROM test_results tr JOIN users u ON u.id = tr.user_id JOIN tests t ON t.id = tr.test_id JOIN courses c ON c.id = t.course_id
           WHERE c.teacher_id = ? ORDER BY tr.submitted_at DESC LIMIT 300""", [user["id"]]))


# ── Thống kê ─────────────────────────────────────────────────
async def gv_stats_data(user_id: int) -> dict:
    """Số học viên, số khóa và tiến độ trung bình từng khóa của một giảng viên."""
    total = await db.query_one(
        """SELECT COUNT(DISTINCT e.user_id) AS total_students, (SELECT COUNT(*) FROM courses WHERE teacher_id = ?) AS total_courses
           FROM enrollments e JOIN courses c ON c.id = e.course_id
           WHERE c.teacher_id = ? AND e.status IN ('active','completed')""", [user_id, user_id])
    per_course = await db.query(
        """SELECT c.id, c.title, c.status, COUNT(DISTINCT e.user_id) AS student_count, ROUND(AVG(e.progress_percent),1) AS avg_progress
           FROM courses c LEFT JOIN enrollments e ON e.course_id = c.id AND e.status IN ('active','completed')
           WHERE c.teacher_id = ? GROUP BY c.id, c.title, c.status ORDER BY student_count DESC, c.created_at DESC""", [user_id])
    return {"total_students": total["total_students"] or 0, "total_courses": total["total_courses"] or 0, "per_course": per_course}


async def gv_lecture_count(user_id: int) -> int:
    return (await db.query_one("SELECT COUNT(*) AS n FROM lectures l JOIN courses c ON c.id=l.course_id WHERE c.teacher_id=?", [user_id]))["n"]


@router.get("/api/gv/stats")
async def gv_stats(request: Request):
    return ok(await gv_stats_data(security.role_required(request, "gv")["id"]))


@router.get("/api/gv/courses/{id}/student-progress")
async def student_progress(request: Request, id: str):
    user = security.role_required(request, "gv")
    course = await db.query_one("SELECT id, title FROM courses WHERE id = ? AND teacher_id = ?", [id, user["id"]])
    if not course:
        return err("Không có quyền", 403)
    total_lectures = (await db.query_one("SELECT COUNT(*) AS total_lectures FROM lectures WHERE course_id = ?", [id]))["total_lectures"]
    students = await db.query(
        """SELECT u.id, u.name, u.email, e.progress_percent, e.status, e.enrolled_at,
                  (SELECT COUNT(*) FROM lecture_progress lp JOIN lectures l ON l.id = lp.lecture_id
                   WHERE l.course_id = ? AND lp.user_id = u.id AND lp.completed = 1) AS completed_lectures
           FROM enrollments e JOIN users u ON u.id = e.user_id
           WHERE e.course_id = ? AND e.status IN ('active','completed') ORDER BY e.enrolled_at DESC""", [id, id])
    results = await db.query(
        """SELECT t.id AS test_id, t.title AS test_title, t.pass_percent, tr.user_id, tr.score, tr.passed, tr.submitted_at
           FROM tests t LEFT JOIN test_results tr ON tr.test_id = t.id
           WHERE t.course_id = ? ORDER BY t.id, tr.submitted_at DESC""", [id])
    tests_map: dict = {}
    latest: dict = {}
    for r in results:
        tests_map.setdefault(r["test_id"], {"id": r["test_id"], "title": r["test_title"], "pass_percent": r["pass_percent"]})
        if r["user_id"]:
            latest.setdefault(f"{r['user_id']}_{r['test_id']}", r)
    # Thứ tự khóa số của object JS: id tăng dần
    tests = [tests_map[k] for k in sorted(tests_map)]
    out = []
    for s in students:
        tl = []
        for t in tests:
            r = latest.get(f"{s['id']}_{t['id']}")
            tl.append({"test_id": t["id"], "test_title": t["title"], "pass_percent": t["pass_percent"],
                       "score": r["score"] if r else None, "passed": bool(r["passed"]) if r else None,
                       "submitted_at": r["submitted_at"] if r else None})
        out.append({**s, "tests": tl})
    return ok({"course": course, "total_lectures": total_lectures, "tests": tests, "students": out})
