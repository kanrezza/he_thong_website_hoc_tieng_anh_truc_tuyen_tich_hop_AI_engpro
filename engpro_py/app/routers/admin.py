"""Quản trị: tài khoản, danh mục, test thử & luyện đề, duyệt khóa học, doanh thu và thống kê
(server.js dòng 1336–2028, 5674–5693)."""
from __future__ import annotations

import re

from fastapi import APIRouter, Request

from .. import db, security, session
from .. import jsutil as js
from ..courses import (TEST_SETTING_DEFAULTS, category_exists, course_info_input, course_outline,
                       section_audio_files, test_settings_input)
from ..exams import load_test_content
from .account import remove_avatar_file
from ..files import CV_DIR, remove_audio_file, remove_file_in, remove_material_file, remove_video_file
from ..http import body, err, ok
from ..learning import js_round
from ..notify import notify

router = APIRouter()


def _page_limit(page, limit, default_limit=20):
    """+page, +limit của JS (chuỗi số)."""
    p = js.number(page if page is not None else 1)
    l = js.number(limit if limit is not None else default_limit)
    return p, l


def _int_param(n: float):
    return int(n) if n == n and n.is_integer() else n


# ── Doanh thu và thống kê ─────────────────────────────────────
@router.get("/api/admin/revenue")
async def revenue(request: Request):
    security.role_required(request, "admin")
    base = "FROM enrollments e JOIN courses c ON c.id=e.course_id WHERE e.status IN ('active','completed') AND e.price > 0"
    month = "date_trunc('month', COALESCE(e.activated_at, e.enrolled_at))"
    total = (await db.query_one(f"SELECT COALESCE(SUM(e.price),0) AS total {base}"))["total"]
    this_month = (await db.query_one(f"SELECT COALESCE(SUM(e.price),0) AS this_month {base} AND {month} = date_trunc('month', NOW())"))["this_month"]
    last_month = (await db.query_one(
        f"SELECT COALESCE(SUM(e.price),0) AS last_month {base} AND {month} = date_trunc('month', NOW() - INTERVAL '1 month')"))["last_month"]
    monthly = await db.query(f"""
      SELECT to_char(COALESCE(e.activated_at, e.enrolled_at),'YYYY-MM') AS month, SUM(e.price) AS revenue, COUNT(*) AS cnt
      {base} AND COALESCE(e.activated_at, e.enrolled_at) >= NOW() - INTERVAL '12 months'
      GROUP BY month ORDER BY month ASC""")
    by_course = await db.query(f"""
      SELECT c.title, c.price, COUNT(*) AS enrollments, SUM(e.price) AS revenue
      {base} GROUP BY c.id ORDER BY revenue DESC LIMIT 15""")
    by_month_course = await db.query(f"""
      SELECT to_char(COALESCE(e.activated_at, e.enrolled_at),'YYYY-MM') AS month,
             c.title AS course_title, MAX(e.price) AS price, COUNT(*) AS enrollments, SUM(e.price) AS revenue
      {base} AND COALESCE(e.activated_at, e.enrolled_at) >= NOW() - INTERVAL '12 months'
      GROUP BY month, c.id ORDER BY month ASC, revenue DESC""")
    return ok({"total": total, "this_month": this_month, "last_month": last_month, "monthly": monthly,
               "by_course": by_course, "by_month_course": by_month_course})


@router.get("/api/admin/analytics")
async def analytics(request: Request, months: str | None = None):
    security.role_required(request, "admin")
    m = js.number(months)
    n_months = int(m) if m in (6, 12, 24) else 12
    series = """SELECT to_char(m, 'YYYY-MM') AS month
                FROM generate_series(date_trunc('month', NOW()) - make_interval(months => ?::int - 1),
                                     date_trunc('month', NOW()), INTERVAL '1 month') AS m"""
    rows = await db.query(f"""WITH months AS ({series}),
       revenue AS (
         SELECT to_char(COALESCE(e.activated_at, e.enrolled_at), 'YYYY-MM') AS month, SUM(e.price) AS revenue, COUNT(*) AS orders
         FROM enrollments e WHERE e.status IN ('active','completed') AND e.price > 0 GROUP BY 1
       ),
       students AS (SELECT to_char(created_at, 'YYYY-MM') AS month, COUNT(*) AS new_students FROM users WHERE role='user' GROUP BY 1),
       enrolls AS (
         SELECT to_char(COALESCE(activated_at, enrolled_at), 'YYYY-MM') AS month, COUNT(*) AS enrollments,
                COUNT(*) FILTER (WHERE status='completed') AS completions
         FROM enrollments WHERE status IN ('active','completed') GROUP BY 1
       )
       SELECT m.month, COALESCE(r.revenue, 0) AS revenue, COALESCE(r.orders, 0) AS orders,
              COALESCE(s.new_students, 0) AS new_students, COALESCE(en.enrollments, 0) AS enrollments
       FROM months m
       LEFT JOIN revenue r ON r.month = m.month
       LEFT JOIN students s ON s.month = m.month
       LEFT JOIN enrolls en ON en.month = m.month
       ORDER BY m.month""", [n_months])
    courses = await db.query("""
      SELECT c.id, c.title, c.level, u.name AS teacher_name,
             COUNT(e.id) AS students,
             COUNT(e.id) FILTER (WHERE e.status='completed') AS completed,
             COUNT(e.id) FILTER (WHERE e.status='active' AND e.progress_percent >= 100) AS finished_unconfirmed,
             COALESCE(ROUND(AVG(e.progress_percent)), 0) AS avg_progress
      FROM courses c
      JOIN users u ON u.id=c.teacher_id
      LEFT JOIN enrollments e ON e.course_id=c.id AND e.status IN ('active','completed')
      WHERE c.status='active'
      GROUP BY c.id, u.name
      ORDER BY students DESC, c.id DESC""")
    totals = await db.query_one("""
      SELECT COUNT(*) FILTER (WHERE status IN ('active','completed')) AS learning,
             COUNT(*) FILTER (WHERE status='completed') AS completed,
             COUNT(*) FILTER (WHERE status='pending') AS pending_enrollments,
             (SELECT COUNT(DISTINCT user_id) FROM learning_days WHERE day >= CURRENT_DATE - 6) AS active_7d,
             (SELECT COUNT(*) FROM users WHERE role='user' AND deleted_at IS NULL) AS students,
             (SELECT COUNT(*) FROM users WHERE role='gv' AND deleted_at IS NULL) AS teachers,
             (SELECT COUNT(*) FROM courses WHERE status='active') AS active_courses,
             (SELECT COUNT(*) FROM courses WHERE status='pending') AS pending_courses,
             (SELECT COALESCE(SUM(e2.price), 0) FROM enrollments e2
               WHERE e2.status IN ('active','completed') AND e2.price > 0) AS total_revenue
      FROM enrollments""")
    current = rows[-1]
    previous = rows[-2] if len(rows) > 1 else {"revenue": 0, "new_students": 0, "orders": 0}

    def change(now, before):
        return js_round((now - before) / before * 100) if before > 0 else None
    return ok({
        "months": [{**r, "revenue": float(r["revenue"])} for r in rows],
        "courses": [{**c, "completion_rate": js_round(c["completed"] / c["students"] * 100) if c["students"] else 0} for c in courses],
        "kpis": {
            "revenue_this_month": float(current["revenue"]), "revenue_change": change(float(current["revenue"]), float(previous["revenue"])),
            "new_students_this_month": current["new_students"], "new_students_change": change(current["new_students"], previous["new_students"]),
            "completion_rate": js_round(totals["completed"] / totals["learning"] * 100) if totals["learning"] else 0,
            "completed": totals["completed"], "learning": totals["learning"],
            "active_learners_7d": totals["active_7d"], "students": totals["students"],
            "revenue_last_month": float(previous["revenue"]), "new_students_last_month": previous["new_students"],
            "total_revenue": float(totals["total_revenue"]), "teachers": totals["teachers"], "active_courses": totals["active_courses"],
            "pending_courses": totals["pending_courses"], "pending_enrollments": totals["pending_enrollments"],
            "finished_unconfirmed": sum(c["finished_unconfirmed"] for c in courses),
        },
    })


@router.get("/api/admin/stats")
async def stats(request: Request):
    security.role_required(request, "admin")
    one = lambda sql: db.query_one(sql)  # noqa: E731
    total_teachers = (await one("SELECT COUNT(*) AS n FROM users WHERE role='gv'"))["n"]
    total_students = (await one("SELECT COUNT(*) AS n FROM users WHERE role='user'"))["n"]
    total_courses = (await one("SELECT COUNT(*) AS n FROM courses WHERE status='active'"))["n"]
    total_enrollments = (await one("SELECT COUNT(*) AS n FROM enrollments"))["n"]
    pending_count = (await one("SELECT COUNT(*) AS n FROM courses WHERE status='pending'"))["n"]
    recent_users = await db.query("SELECT id,name,email,role,created_at FROM users WHERE role!='admin' ORDER BY created_at DESC LIMIT 5")
    pending_courses = await db.query("""
      SELECT c.id,c.title,c.status,c.created_at,u.name AS teacher_name,cat.name AS category_name
      FROM courses c JOIN users u ON u.id=c.teacher_id LEFT JOIN categories cat ON cat.id=c.category_id
      WHERE c.status='pending' ORDER BY c.created_at DESC LIMIT 5""")
    return ok({"total_teachers": total_teachers, "total_students": total_students, "total_courses": total_courses,
               "total_enrollments": total_enrollments, "pending_count": pending_count,
               "recent_users": recent_users, "pending_courses": pending_courses})


@router.get("/api/admin/students-progress")
async def students_progress(request: Request):
    security.role_required(request, "admin")
    return ok(await db.query("""
      SELECT u.id, u.name, u.email, u.status, u.created_at,
             COUNT(DISTINCT e.id) AS courses_enrolled, ROUND(AVG(e.progress_percent), 1) AS avg_progress,
             MAX(e.enrolled_at) AS last_enrolled, ROUND(AVG(tr.score), 1) AS avg_score
      FROM users u
      LEFT JOIN enrollments e  ON e.user_id  = u.id AND e.status IN ('active','completed')
      LEFT JOIN test_results tr ON tr.user_id = u.id
      WHERE u.role = 'user'
      GROUP BY u.id, u.name, u.email, u.status, u.created_at
      ORDER BY courses_enrolled DESC, last_enrolled DESC"""))


# ── Tài khoản ────────────────────────────────────────────────
def admin_user_input(b: dict, current: dict | None) -> dict:
    def pick(key):
        return current[key] if key not in b and current else b.get(key)
    name = js.string(pick("name")).strip()
    email = js.string(pick("email")).strip().lower()
    role = pick("role")
    status = pick("status")
    status = "active" if status is None else status
    phone = js.string(pick("phone")).strip() or None
    specialty = js.or_none(pick("specialty"))
    if security.person_name_error(name):
        return {"error": security.person_name_error(name)}
    if not re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]+", email) or len(email) > 150:
        return {"error": "Email không hợp lệ"}
    if role not in ("user", "gv"):
        return {"error": "Vai trò không hợp lệ"}
    if status not in ("active", "locked"):
        return {"error": "Trạng thái không hợp lệ"}
    if phone and len(phone) > 20:
        return {"error": "Số điện thoại tối đa 20 ký tự"}
    if specialty and specialty not in ("IELTS", "TOEFL", "TOEIC"):
        return {"error": "Chuyên môn không hợp lệ"}
    return {"name": name, "email": email, "role": role, "status": status, "phone": phone,
            "specialty": specialty if role == "gv" else None}


@router.get("/api/admin/users")
async def list_users(request: Request, role: str | None = None, search: str | None = None, page: str | None = None, limit: str | None = None):
    security.role_required(request, "admin")
    where, params = "WHERE u.role!='admin'", []
    if role:
        where += " AND u.role=?"
        params.append(role)
    if search:
        where += " AND (u.name ILIKE ? OR u.email ILIKE ?)"
        params += [f"%{search}%", f"%{search}%"]
    p, l = _page_limit(page, limit)
    total = (await db.query_one(f"SELECT COUNT(*) AS total FROM users u {where}", params))["total"]
    rows = await db.query(
        f"""SELECT u.id,u.name,u.email,u.role,u.status,u.phone,u.specialty,u.cv_url,u.created_at FROM users u {where}
            ORDER BY u.created_at DESC LIMIT ? OFFSET ?""", [*params, _int_param(l), _int_param((p - 1) * l)])
    return ok({"total": total, "rows": rows})


@router.post("/api/admin/users")
async def create_user(request: Request):
    security.role_required(request, "admin")
    b = await body(request)
    password = b.get("password")
    data = admin_user_input(b, None)
    if "error" in data:
        return err(data["error"])
    if security.password_error(password):
        return err(security.password_error(password))
    if await db.query_one("SELECT id FROM users WHERE email=?", [data["email"]]):
        return err("Email đã tồn tại")
    hashed = await security.hash_password(password)
    r = await db.query("INSERT INTO users (name,email,password,role,phone,specialty) VALUES (?,?,?,?,?,?) RETURNING id",
                       [data["name"], data["email"], hashed, data["role"], data["phone"], data["specialty"]])
    return ok({"id": r.insert_id}, 201)


@router.put("/api/admin/users/{id}")
async def update_user(request: Request, id: str):
    security.role_required(request, "admin")
    if not re.fullmatch(r"\d+", id):
        return err("Không tìm thấy tài khoản", 404)
    current = await db.query_one("SELECT * FROM users WHERE id=? AND deleted_at IS NULL", [id])
    if not current:
        return err("Không tìm thấy tài khoản", 404)
    if current["role"] == "admin":
        return err("Không sửa tài khoản quản trị tại đây", 403)
    data = admin_user_input(await body(request), current)
    if "error" in data:
        return err(data["error"])
    if await db.query_one("SELECT id FROM users WHERE email=? AND id<>?", [data["email"], current["id"]]):
        return err("Email đã được tài khoản khác sử dụng")
    await db.query("UPDATE users SET name=?,email=?,role=?,status=?,phone=?,specialty=? WHERE id=?",
                   [data["name"], data["email"], data["role"], data["status"], data["phone"], data["specialty"], current["id"]])
    if data["status"] == "locked" or data["role"] != current["role"]:
        await security.bump_session_version(current["id"])
    return ok()


@router.delete("/api/admin/users/{id}")
async def delete_user(request: Request, id: str):
    """Xóa hẳn tài khoản; không xóa được nếu làm mất dữ liệu học tập hoặc lịch sử thanh toán."""
    security.role_required(request, "admin")
    if not re.fullmatch(r"\d+", id):
        return err("Không tìm thấy tài khoản", 404)
    target = await db.query_one(
        """SELECT u.id, u.role, u.avatar, u.cv_url,
                  EXISTS (SELECT 1 FROM courses c JOIN enrollments e ON e.course_id=c.id WHERE c.teacher_id=u.id) AS teaches_students,
                  EXISTS (SELECT 1 FROM payments p WHERE p.user_id=u.id AND p.status='paid') AS has_payments
           FROM users u WHERE u.id=?""", [id])
    if not target:
        return err("Không tìm thấy tài khoản", 404)
    if target["role"] == "admin":
        return err("Không xóa được tài khoản quản trị", 403)
    if target["teaches_students"]:
        return err("Giảng viên đang có khóa học có học viên nên không xóa được. Hãy khóa tài khoản để giữ dữ liệu học tập.", 409)
    if target["has_payments"]:
        return err("Học viên đã có giao dịch thanh toán nên không xóa được. Hãy khóa tài khoản để giữ lịch sử thanh toán.", 409)
    videos = await db.query("SELECT l.video_path FROM lectures l JOIN courses c ON c.id=l.course_id WHERE c.teacher_id=? AND l.video_path IS NOT NULL", [target["id"]])
    materials = await db.query("SELECT m.filepath FROM materials m JOIN courses c ON c.id=m.course_id WHERE c.teacher_id=?", [target["id"]])
    audio = await section_audio_files("test_id IN (SELECT t.id FROM tests t JOIN courses c ON c.id=t.course_id WHERE c.teacher_id=?)", [target["id"]])
    await db.query("DELETE FROM users WHERE id=?", [target["id"]])
    for v in videos:
        remove_video_file(v["video_path"])
    for m in materials:
        remove_material_file(m["filepath"])
    for a in audio:
        remove_audio_file(a)
    remove_avatar_file(target["avatar"])
    if (target["cv_url"] or "").startswith("uploads/cv/"):
        remove_file_in(CV_DIR, target["cv_url"])
    return ok()


@router.post("/api/admin/users/{id}/toggle")
async def toggle_user(request: Request, id: str):
    security.role_required(request, "admin")
    u = await db.query_one("SELECT status FROM users WHERE id=?", [id])
    if not u:
        return err("Không tìm thấy user", 404)
    new_status = "locked" if u["status"] == "active" else "active"
    await db.query("UPDATE users SET status=? WHERE id=?", [new_status, id])
    if new_status == "locked":
        await security.bump_session_version(id)
    return ok({"status": new_status})


@router.get("/api/admin/users/{id}/progress")
async def user_progress(request: Request, id: str):
    security.role_required(request, "admin")
    user = await db.query_one("SELECT id, name, email, status FROM users WHERE id=? AND role='user'", [id])
    if not user:
        return err("Không tìm thấy học viên", 404)
    enroll_rows = await db.query(
        """SELECT e.course_id, e.status, e.progress_percent, e.enrolled_at, c.title AS course_title, c.price,
                  cat.name AS category_name, cat.type AS category_type
           FROM enrollments e JOIN courses c ON c.id = e.course_id LEFT JOIN categories cat ON cat.id = c.category_id
           WHERE e.user_id = ? ORDER BY e.enrolled_at DESC""", [id])
    if not enroll_rows:
        return ok({"user": user, "courses": []})
    tests = await db.query("SELECT id, course_id, title, pass_percent FROM tests WHERE course_id IN (?)", [[e["course_id"] for e in enroll_rows]])
    latest = {}
    if tests:
        rows = await db.query(
            """SELECT tr.test_id, tr.score, tr.passed, tr.submitted_at FROM test_results tr
               INNER JOIN (SELECT test_id, MAX(submitted_at) AS latest FROM test_results WHERE user_id=? AND test_id IN (?) GROUP BY test_id) mx
                 ON mx.test_id=tr.test_id AND mx.latest=tr.submitted_at
               WHERE tr.user_id=?""", [id, [t["id"] for t in tests], id])
        latest = {r["test_id"]: r for r in rows}
    courses = []
    for e in enroll_rows:
        tlist = []
        for t in tests:
            if t["course_id"] != e["course_id"]:
                continue
            r = latest.get(t["id"])
            tlist.append({"test_id": t["id"], "test_title": t["title"], "pass_percent": t["pass_percent"],
                          "score": r["score"] if r else None, "passed": r["passed"] if r else None,
                          "submitted_at": r["submitted_at"] if r else None})
        courses.append({"course_id": e["course_id"], "course_title": e["course_title"], "category_name": e["category_name"],
                        "category_type": e["category_type"], "enroll_status": e["status"], "progress_percent": e["progress_percent"],
                        "enrolled_at": e["enrolled_at"], "price": e["price"] or 0, "tests": tlist})
    return ok({"user": user, "courses": courses})


# ── Danh mục ─────────────────────────────────────────────────
@router.get("/api/admin/categories")
async def list_categories(request: Request):
    if not session.get(request).user:
        return err("Chưa đăng nhập", 401)
    return ok(await db.query("""
        SELECT c.*,
          (SELECT COUNT(*) FROM courses WHERE category_id=c.id AND status='active') AS course_count,
          (SELECT COUNT(*) FROM enrollments e JOIN courses co ON co.id=e.course_id WHERE co.category_id=c.id) AS student_count
        FROM categories c ORDER BY c.id"""))


@router.post("/api/admin/categories")
async def create_category(request: Request):
    security.role_required(request, "admin")
    b = await body(request)
    if not js.truthy(b.get("name")) or not js.truthy(b.get("type")):
        return err("Thiếu tên hoặc loại chứng chỉ")
    r = await db.query("INSERT INTO categories (name,type,description) VALUES (?,?,?) RETURNING id",
                       [b["name"], b["type"], js.or_none(b.get("description"))])
    return ok({"id": r.insert_id}, 201)


@router.put("/api/admin/categories/{id}")
async def update_category(request: Request, id: str):
    security.role_required(request, "admin")
    b = await body(request)
    await db.query("UPDATE categories SET name=?,type=?,description=? WHERE id=?",
                   [b.get("name"), b.get("type"), js.or_none(b.get("description")), id])
    return ok()


@router.delete("/api/admin/categories/{id}")
async def delete_category(request: Request, id: str):
    security.role_required(request, "admin")
    cnt = (await db.query_one("SELECT COUNT(*) AS cnt FROM courses WHERE category_id=?", [id]))["cnt"]
    if cnt > 0:
        return err("Không thể xóa danh mục đang có khóa học")
    await db.query("DELETE FROM categories WHERE id=?", [id])
    return ok()


# ── Test thử & luyện đề ──────────────────────────────────────
async def admin_tests_data(viewer: dict | None, type: str | None = None) -> list:
    """Đề đang công khai và đã có câu hỏi; đã đăng nhập thì kèm lượt đã làm và điểm."""
    p = [viewer["id"], viewer["id"]] if viewer else []
    mine_cols = """, my.attempts_used, my.best_score, my.last_score, my.last_passed, my.last_submitted_at,
                     EXISTS (SELECT 1 FROM test_attempts a WHERE a.admin_test_id=t.id AND a.user_id=? AND a.submitted_at IS NULL
                             AND (a.deadline_at IS NULL OR a.deadline_at > NOW())) AS in_progress"""
    mine_join = """LEFT JOIN LATERAL (
                SELECT COUNT(*) AS attempts_used, MAX(r.score) AS best_score, MAX(r.submitted_at) AS last_submitted_at,
                       (ARRAY_AGG(r.score ORDER BY r.submitted_at DESC, r.id DESC))[1] AS last_score,
                       (ARRAY_AGG(r.passed ORDER BY r.submitted_at DESC, r.id DESC))[1] AS last_passed
                FROM admin_test_results r WHERE r.admin_test_id=t.id AND r.user_id=?) my ON TRUE"""
    q = f"""SELECT t.id, t.title, t.type, t.skill, t.difficulty, t.description,
                   t.duration_minutes, qc.question_count AS num_questions, qc.question_count, t.pass_percent, t.max_attempts,
                   cat.name AS category_name, cat.type AS category_type,
                   (SELECT COUNT(*) FROM test_sections s WHERE s.admin_test_id=t.id AND s.type='listening') AS listening_sections,
                   (SELECT COUNT(*) FROM test_sections s WHERE s.admin_test_id=t.id AND s.type='reading') AS reading_sections,
                   (SELECT COUNT(DISTINCT r.user_id) FROM admin_test_results r WHERE r.admin_test_id=t.id) AS taker_count
                   {mine_cols if viewer else ''}
            FROM admin_tests t
            LEFT JOIN categories cat ON cat.id=t.category_id
            JOIN LATERAL (SELECT COUNT(*) AS question_count FROM admin_questions aq WHERE aq.admin_test_id=t.id) qc ON qc.question_count > 0
            {mine_join if viewer else ''}
            WHERE t.status='active'"""
    if type:
        q += " AND t.type=?"
        p.append(type)
    q += " ORDER BY t.created_at DESC"
    rows = await db.query(q, p)
    if viewer:
        rows = [{**r, "in_progress": bool(r["in_progress"]),
                 "last_passed": None if r["last_passed"] is None else bool(r["last_passed"])} for r in rows]
    return rows


@router.get("/api/public/admin-tests")
async def public_admin_tests(request: Request, type: str | None = None):
    return ok(await admin_tests_data(session.get(request).user, type))


def admin_test_status_input(value, fallback):
    if value is None or value == "":
        return fallback
    if value == "inactive":
        return "draft"
    return value if value in ("active", "draft") else None


@router.get("/api/admin/admin-tests")
async def list_admin_tests(request: Request, type: str | None = None):
    security.role_required(request, "admin")
    q = """SELECT t.*, cat.name AS category_name, cat.type AS category_type,
                  (SELECT COUNT(*) FROM admin_questions aq WHERE aq.admin_test_id=t.id) AS question_count,
                  (SELECT COUNT(*) FROM admin_test_results r WHERE r.admin_test_id=t.id) AS attempt_count,
                  (SELECT COUNT(DISTINCT r.user_id) FROM admin_test_results r WHERE r.admin_test_id=t.id) AS taker_count,
                  (SELECT ROUND(AVG(r.score)) FROM admin_test_results r WHERE r.admin_test_id=t.id) AS avg_score
           FROM admin_tests t LEFT JOIN categories cat ON cat.id=t.category_id"""
    p = []
    if type:
        q += " WHERE t.type=?"
        p.append(type)
    q += " ORDER BY t.created_at DESC"
    return ok(await db.query(q, p))


@router.post("/api/admin/admin-tests")
async def create_admin_test(request: Request):
    security.role_required(request, "admin")
    b = await body(request)
    if not js.truthy(b.get("title")) or not js.truthy(b.get("type")):
        return err("Thiếu thông tin")
    if b["type"] not in ("test_thu", "luyen_de"):
        return err("Loại đề không hợp lệ")
    status = admin_test_status_input(b.get("status"), "active")
    if not status:
        return err("Trạng thái không hợp lệ")
    s = test_settings_input(b, {**TEST_SETTING_DEFAULTS, "duration_minutes": 60})
    if "error" in s:
        return err(s["error"])
    r = await db.query(
        """INSERT INTO admin_tests (title,type,category_id,skill,difficulty,description,duration_minutes,num_questions,pass_percent,
                                    max_attempts,shuffle_questions,shuffle_options,status)
           VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?) RETURNING id""",
        [b["title"], b["type"], js.or_none(b.get("category_id")), js.or_none(b.get("skill")), js.or_none(b.get("difficulty")),
         js.or_none(b.get("description")), s["duration_minutes"], b.get("num_questions") or 30, s["pass_percent"],
         s["max_attempts"], s["shuffle_questions"], s["shuffle_options"], status])
    return ok({"id": r.insert_id}, 201)


@router.put("/api/admin/admin-tests/{id}")
async def update_admin_test(request: Request, id: str):
    security.role_required(request, "admin")
    b = await body(request)
    if not js.truthy(b.get("title")):
        return err("Thiếu tiêu đề")
    current = await db.query_one("SELECT * FROM admin_tests WHERE id=?", [id])
    if not current:
        return err("Không tìm thấy đề", 404)
    status = admin_test_status_input(b.get("status"), current["status"])
    if not status:
        return err("Trạng thái không hợp lệ")
    s = test_settings_input(b, current)
    if "error" in s:
        return err(s["error"])
    await db.query(
        """UPDATE admin_tests SET title=?,category_id=?,skill=?,difficulty=?,description=?,duration_minutes=?,num_questions=?,pass_percent=?,
                  max_attempts=?,shuffle_questions=?,shuffle_options=?,status=? WHERE id=?""",
        [b["title"], js.or_none(b.get("category_id")), js.or_none(b.get("skill")), js.or_none(b.get("difficulty")),
         js.or_none(b.get("description")), s["duration_minutes"], b.get("num_questions") or current["num_questions"],
         s["pass_percent"], s["max_attempts"], s["shuffle_questions"], s["shuffle_options"], status, id])
    return ok()


@router.delete("/api/admin/admin-tests/{id}")
async def delete_admin_test(request: Request, id: str):
    security.role_required(request, "admin")
    audio = await section_audio_files("admin_test_id=?", [id])
    await db.query("DELETE FROM admin_tests WHERE id=?", [id])
    for a in audio:
        remove_audio_file(a)
    return ok()


# ── Khóa học ─────────────────────────────────────────────────
@router.get("/api/admin/courses")
async def list_courses(request: Request, status: str | None = None, search: str | None = None, type: str | None = None,
                       page: str | None = None, limit: str | None = None):
    security.role_required(request, "admin")
    where, params = "WHERE 1=1", []
    if status:
        where += " AND c.status=?"
        params.append(status)
    if search:
        where += " AND c.title ILIKE ?"
        params.append(f"%{search}%")
    if type:
        where += " AND c.category_id IN (SELECT id FROM categories WHERE type=?)"
        params.append(type.upper())
    p, l = _page_limit(page, limit)
    total = (await db.query_one(f"SELECT COUNT(*) AS total FROM courses c {where}", params))["total"]
    rows = await db.query(
        f"""SELECT c.id, c.title, c.status, c.price, c.created_at, c.submitted_at, c.reviewed_at, c.reject_reason,
                   u.name AS teacher_name, cat.name AS category_name, cat.type AS category_type,
                   (SELECT COUNT(*) FROM lectures l WHERE l.course_id=c.id) AS lecture_count,
                   (SELECT COUNT(*) FROM materials m WHERE m.course_id=c.id) AS material_count,
                   (SELECT COUNT(*) FROM tests t WHERE t.course_id=c.id) AS test_count,
                   COUNT(DISTINCT e.user_id) AS student_count,
                   SUM(CASE WHEN e.status='completed' THEN 1 ELSE 0 END) AS completed_count
            FROM courses c
            LEFT JOIN users u        ON u.id  = c.teacher_id
            LEFT JOIN categories cat ON cat.id = c.category_id
            LEFT JOIN enrollments e  ON e.course_id = c.id AND e.status IN ('active','completed')
            {where}
            GROUP BY c.id, c.title, c.status, c.price, c.created_at, c.submitted_at, c.reviewed_at, c.reject_reason, u.name, cat.name, cat.type
            ORDER BY {'c.submitted_at NULLS LAST, c.id' if status == 'pending' else 'c.created_at DESC'} LIMIT ? OFFSET ?""",
        [*params, _int_param(l), _int_param((p - 1) * l)])
    return ok({"total": total, "rows": rows})


@router.get("/api/admin/tests/{id}/content")
async def test_content(request: Request, id: str):
    security.role_required(request, "admin")
    if not re.fullmatch(r"\d+", id):
        return err("Không tìm thấy bài kiểm tra", 404)
    test = await db.query_one("SELECT id, title, course_id, duration_minutes, pass_percent FROM tests WHERE id=?", [id])
    if not test:
        return err("Không tìm thấy bài kiểm tra", 404)
    return ok({"test": test, **(await load_test_content("course", test["id"], True))})


@router.get("/api/admin/courses/{id}/outline")
async def course_outline_admin(request: Request, id: str):
    security.role_required(request, "admin")
    outline = await course_outline(id)
    if not outline:
        return err("Không tìm thấy khóa học", 404)
    teacher = await db.query_one(
        """SELECT id, name, email, specialty, bio, cv_url, avatar, created_at,
                  (SELECT COUNT(*) FROM courses WHERE teacher_id=u.id AND status='active') AS active_courses
           FROM users u WHERE id=?""", [outline["course"]["teacher_id"]])
    return ok({**outline, "teacher": teacher or None})


@router.put("/api/admin/courses/{id}")
async def update_course(request: Request, id: str):
    """action: approve | reject (kèm reason) | lock | unlock; không có action thì sửa thông tin."""
    security.role_required(request, "admin")
    if not re.fullmatch(r"\d+", id):
        return err("Không tìm thấy khóa học", 404)
    b = await body(request)
    action = b.get("action")
    course = await db.query_one("SELECT * FROM courses WHERE id=?", [id])
    if not course:
        return err("Không tìm thấy khóa học", 404)
    teacher_link = f"dashboard-gv.html#course-{course['id']}"
    if action == "approve":
        if course["status"] == "active":
            return ok({"status": "active"})
        await db.query("""UPDATE courses SET status='active', reject_reason=NULL, reviewed_at=NOW(), published_at=COALESCE(published_at, NOW())
                          WHERE id=?""", [course["id"]])
        await notify(course["teacher_id"], type="course_approved", title=f"Khóa học \"{course['title']}\" đã được duyệt",
                     body="Khóa học đã hiển thị trên trang Khóa học, học viên có thể đăng ký ngay.", link=teacher_link)
        return ok({"status": "active"})
    if action == "reject":
        reason = js.string(b.get("reason")).strip()
        if not reason:
            return err("Nhập lý do từ chối để giảng viên biết cần sửa gì")
        if len(reason) > 2000:
            return err("Lý do tối đa 2000 ký tự")
        if course["status"] not in ("pending", "draft"):
            return err("Chỉ từ chối được khóa học đang chờ duyệt", 409)
        await db.query("UPDATE courses SET status='rejected', reject_reason=?, reviewed_at=NOW() WHERE id=?", [reason, course["id"]])
        await notify(course["teacher_id"], type="course_rejected", title=f"Khóa học \"{course['title']}\" cần chỉnh sửa trước khi duyệt",
                     body=reason, link=teacher_link)
        return ok({"status": "rejected"})
    if action in ("lock", "unlock"):
        frm, to = ("active", "locked") if action == "lock" else ("locked", "active")
        if course["status"] != frm:
            return err("Chỉ tạm khóa được khóa học đang hoạt động" if action == "lock" else "Khóa học không bị khóa", 409)
        await db.query("UPDATE courses SET status=? WHERE id=?", [to, course["id"]])
        return ok({"status": to})
    if js.truthy(action):
        return err("Thao tác không hợp lệ")
    info = course_info_input(b, course)
    if "error" in info:
        return err(info["error"])
    if info.get("category_id") and not await category_exists(info["category_id"]):
        return err("Danh mục không tồn tại")
    if info:
        await db.query(f"UPDATE courses SET {', '.join(f'{f}=?' for f in info)} WHERE id=?", [*info.values(), course["id"]])
    return ok()


@router.delete("/api/admin/courses/{id}")
async def delete_course(request: Request, id: str):
    security.role_required(request, "admin")
    audio = await section_audio_files("test_id IN (SELECT id FROM tests WHERE course_id=?)", [id])
    materials = await db.query("SELECT filepath FROM materials WHERE course_id=?", [id])
    async with db.transaction() as conn:
        tests = await conn.query("SELECT id FROM tests WHERE course_id=?", [id])
        if tests:
            tids = [t["id"] for t in tests]
            await conn.query("DELETE FROM test_results WHERE test_id IN (?)", [tids])
            await conn.query("DELETE FROM questions WHERE test_id IN (?)", [tids])
        await conn.query("DELETE FROM tests WHERE course_id=?", [id])
        lecs = await conn.query("SELECT id, video_path FROM lectures WHERE course_id=?", [id])
        if lecs:
            lids = [l["id"] for l in lecs]
            for table in ("lecture_progress", "teacher_feedback", "feedback", "materials"):
                await conn.query(f"DELETE FROM {table} WHERE lecture_id IN (?)", [lids])
        for sql in ("DELETE FROM lectures WHERE course_id=?", "DELETE FROM materials WHERE course_id=?",
                    "DELETE FROM enrollments WHERE course_id=?", "DELETE FROM feedback WHERE course_id=?",
                    "DELETE FROM teacher_feedback WHERE course_id=?", "DELETE FROM courses WHERE id=?"):
            await conn.query(sql, [id])
    for l in lecs:
        remove_video_file(l["video_path"])
    for a in audio:
        remove_audio_file(a)
    for m in materials:
        remove_material_file(m["filepath"])
    return ok()


@router.get("/api/admin/courses/{id}/students")
async def course_students(request: Request, id: str):
    security.role_required(request, "admin")
    return ok(await db.query(
        """SELECT u.id, u.name, u.email, e.status, e.progress_percent, e.enrolled_at
           FROM enrollments e JOIN users u ON u.id = e.user_id WHERE e.course_id = ? ORDER BY e.enrolled_at DESC""", [id]))
