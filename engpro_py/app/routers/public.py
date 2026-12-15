"""Trang chủ, danh sách và chi tiết khóa học công khai, đánh giá khóa học (server.js dòng 1059–1334)."""
from __future__ import annotations

import re

from fastapi import APIRouter, Request

from .. import db, security, session
from ..courses import parse_objectives
from ..http import body, err, ok
from ..learning import js_round
from ..notify import notify

router = APIRouter()


def _int_or(value, default: int) -> int:
    m = re.match(r"\s*([+-]?\d+)", str(value or ""))
    return int(m.group(1)) if m and int(m.group(1)) else default


async def home_data() -> dict:
    """Số liệu thật cho trang chủ."""
    stats = await db.query_one(
        """SELECT (SELECT COUNT(*) FROM courses WHERE status='active') AS courses,
                  (SELECT COUNT(*) FROM users WHERE role='user' AND deleted_at IS NULL) AS students,
                  (SELECT COUNT(*) FROM users WHERE role='gv' AND status='active' AND deleted_at IS NULL) AS teachers,
                  (SELECT COUNT(*) FROM admin_tests t WHERE t.status='active'
                     AND EXISTS (SELECT 1 FROM admin_questions q WHERE q.admin_test_id=t.id)) AS practice_tests""")
    # Đánh giá tốt gần đây có nhận xét, mỗi học viên một đánh giá
    reviews = await db.query(
        """SELECT DISTINCT ON (r.user_id) r.rating, r.comment, r.created_at, u.name AS user_name, c.id AS course_id, c.title AS course_title
           FROM course_reviews r
           JOIN users u ON u.id=r.user_id AND u.deleted_at IS NULL
           JOIN courses c ON c.id=r.course_id AND c.status='active'
           WHERE r.hidden=0 AND r.rating >= 4 AND r.comment IS NOT NULL AND LENGTH(r.comment) >= 20
           ORDER BY r.user_id, r.created_at DESC""")
    reviews.sort(key=lambda r: r["created_at"], reverse=True)
    out = [{**{k: v for k, v in r.items() if k != "created_at"}, "comment": r["comment"][:300]} for r in reviews[:4]]
    return {"stats": stats, "reviews": out}


@router.get("/api/public/home")
async def home():
    return ok(await home_data())


async def courses_data(user_id: int | None, type: str | None = None) -> list:
    """Danh sách khóa học đã được duyệt, kèm trạng thái đăng ký của người đang xem."""
    enroll_sub = ",(SELECT status FROM enrollments WHERE course_id=c.id AND user_id=? LIMIT 1) AS enroll_status" if user_id else ""
    sql = f"""
      SELECT c.id, c.title, c.description, c.price, c.band_from, c.band_to, c.level,
             cat.name AS category_name, cat.type AS category_type,
             u.name  AS teacher_name,
             (SELECT COUNT(*) FROM enrollments WHERE course_id=c.id AND status IN ('active','completed')) AS student_count,
             (SELECT COUNT(*) FROM lectures   WHERE course_id=c.id) AS lecture_count,
             (SELECT ROUND(AVG(rating)::numeric, 1) FROM course_reviews WHERE course_id=c.id AND hidden=0) AS avg_rating,
             (SELECT COUNT(*) FROM course_reviews WHERE course_id=c.id AND hidden=0) AS rating_count
             {enroll_sub}
      FROM courses c
      LEFT JOIN categories cat ON cat.id = c.category_id
      LEFT JOIN users      u   ON u.id   = c.teacher_id
      WHERE c.status = 'active'"""
    params = [user_id] if user_id else []
    if type:
        sql += " AND cat.type = ?"
        params.append(type)
    sql += " ORDER BY c.created_at DESC"
    return await db.query(sql, params)


@router.get("/api/courses")
async def list_courses(request: Request, type: str | None = None):
    user = session.get(request).user
    return ok(await courses_data(user["id"] if user else None, type))


def can_preview_course(viewer: dict | None, course: dict) -> bool:
    return bool(viewer) and (viewer["role"] == "admin" or (viewer["role"] == "gv" and course["teacher_id"] == viewer["id"]))


async def rating_summary(course_id) -> dict:
    """Điểm trung bình và số lượt đánh giá theo từng mức sao (không tính đánh giá admin đã ẩn)."""
    rows = await db.query("SELECT rating, COUNT(*) AS n FROM course_reviews WHERE course_id=? AND hidden=0 GROUP BY rating", [course_id])
    distribution = {"1": 0, "2": 0, "3": 0, "4": 0, "5": 0}
    for r in rows:
        distribution[str(r["rating"])] = r["n"]
    count = sum(r["n"] for r in rows)
    average = js_round(sum(r["rating"] * r["n"] for r in rows) / count * 10) / 10 if count else None
    return {"average": average, "count": count, "distribution": distribution}


def review_permission(user: dict | None, enroll: dict | None) -> dict:
    """Học viên được đánh giá khi đang học hoặc đã hoàn thành khóa và đã học xong ít nhất một bài giảng."""
    if not user:
        return {"allowed": False, "reason": "Đăng nhập để đánh giá khóa học"}
    if user["role"] != "user":
        return {"allowed": False, "reason": "Chỉ học viên của khóa học mới đánh giá được"}
    if not enroll or enroll["status"] not in ("active", "completed"):
        return {"allowed": False, "reason": "Bạn cần đăng ký và được kích hoạt vào khóa học để đánh giá"}
    if enroll["status"] == "active" and not ((enroll["progress_percent"] or 0) > 0):
        return {"allowed": False, "reason": "Hãy học xong ít nhất một bài giảng rồi quay lại đánh giá nhé"}
    return {"allowed": True, "reason": None}


async def course_data(viewer: dict | None, id: str) -> dict | None:
    """Thông tin để học viên quyết định trước khi đăng ký. GV của khóa và admin xem trước được khóa chưa duyệt."""
    if not re.fullmatch(r"\d{1,9}", id):
        return None
    course = await db.query_one(
        """SELECT c.id, c.title, c.description, c.objectives, c.price, c.level, c.band_from, c.band_to, c.status, c.teacher_id,
                  c.due_weekday, c.due_time, c.published_at, c.updated_at, cat.name AS category_name, cat.type AS category_type
           FROM courses c LEFT JOIN categories cat ON cat.id=c.category_id WHERE c.id=?""", [id])
    if not course or (course["status"] != "active" and not can_preview_course(viewer, course)):
        return None
    teacher = await db.query_one(
        """SELECT u.id, CASE WHEN u.deleted_at IS NULL THEN u.name ELSE 'Giảng viên EngPro' END AS name,
                  CASE WHEN u.deleted_at IS NULL THEN u.avatar END AS avatar,
                  CASE WHEN u.deleted_at IS NULL THEN u.bio END AS bio, u.specialty,
                  (SELECT COUNT(*) FROM courses c1 WHERE c1.teacher_id=u.id AND c1.status='active') AS course_count,
                  (SELECT COUNT(DISTINCT e.user_id) FROM enrollments e JOIN courses c2 ON c2.id=e.course_id
                    WHERE c2.teacher_id=u.id AND e.status IN ('active','completed')) AS student_count,
                  (SELECT ROUND(AVG(r.rating)::numeric, 1) FROM course_reviews r JOIN courses c3 ON c3.id=r.course_id
                    WHERE c3.teacher_id=u.id AND c3.status='active' AND r.hidden=0) AS avg_rating,
                  (SELECT COUNT(*) FROM course_reviews r JOIN courses c4 ON c4.id=r.course_id
                    WHERE c4.teacher_id=u.id AND c4.status='active' AND r.hidden=0) AS rating_count
           FROM users u WHERE u.id=?""", [course["teacher_id"]])
    lectures = await db.query(
        """SELECT l.id, l.title, l.skill, l.description, l.duration_minutes, l.video_duration, l.week_number,
                  l.video_path IS NOT NULL AS has_video,
                  (SELECT COUNT(*) FROM materials m WHERE m.lecture_id=l.id) AS material_count,
                  (SELECT COUNT(*) FROM tests t WHERE t.lecture_id=l.id) AS test_count,
                  (SELECT COUNT(*) FROM questions q JOIN tests t ON t.id=q.test_id WHERE t.lecture_id=l.id) AS question_count
           FROM lectures l WHERE l.course_id=? ORDER BY l.order_num, l.id""", [course["id"]])
    cid = course["id"]
    counts = await db.query_one(
        """SELECT (SELECT COUNT(*) FROM enrollments WHERE course_id=? AND status IN ('active','completed')) AS student_count,
                  (SELECT COUNT(*) FROM enrollments WHERE course_id=? AND status='completed') AS completed_count,
                  (SELECT COUNT(*) FROM materials WHERE course_id=?) AS material_count,
                  (SELECT COUNT(*) FROM tests WHERE course_id=?) AS test_count""", [cid, cid, cid, cid])
    me = None
    if viewer:
        enroll = await db.query_one("SELECT status, progress_percent FROM enrollments WHERE user_id=? AND course_id=?", [viewer["id"], cid])
        review = await db.query_one(
            "SELECT id, rating, comment, hidden, teacher_reply, replied_at, created_at, updated_at FROM course_reviews WHERE user_id=? AND course_id=?",
            [viewer["id"], cid])
        me = {
            "role": viewer["role"], "is_teacher": viewer["id"] == course["teacher_id"],
            "enroll_status": enroll["status"] if enroll else None,
            "progress_percent": enroll["progress_percent"] if enroll else None,
            "review": {**review, "hidden": bool(review["hidden"])} if review else None,
            "review_permission": review_permission(viewer, enroll) if course["status"] == "active"
            else {"allowed": False, "reason": "Khóa học chưa công khai"},
        }
    info = {k: v for k, v in course.items() if k not in ("teacher_id", "objectives")}
    return {
        "course": {**info, "objectives": parse_objectives(course["objectives"]), "preview": course["status"] != "active"},
        "teacher": teacher,
        "lectures": [{**l, "has_video": bool(l["has_video"])} for l in lectures],
        "stats": {
            **counts,
            "lecture_count": len(lectures),
            "video_seconds": sum(l["video_duration"] or (l["duration_minutes"] or 0) * 60 for l in lectures),
            "weeks": max([0] + [l["week_number"] or 0 for l in lectures]),
        },
        "rating": await rating_summary(cid),
        "me": me,
    }


@router.get("/api/courses/{id}")
async def course_detail(request: Request, id: str):
    data = await course_data(session.get(request).user, id)
    return ok(data) if data else err("Không tìm thấy khóa học", 404)


def parse_stars(rating: str | None) -> int | None:
    """Mức sao để lọc đánh giá (1–5), không hợp lệ thì coi như không lọc."""
    try:
        stars = float(rating) if rating not in (None, "") else float("nan")
    except ValueError:
        return None
    return int(stars) if stars.is_integer() and 1 <= stars <= 5 else None


async def reviews_data(viewer: dict | None, id: str, page_n: int, limit_n: int, stars: int | None) -> dict | None:
    """Đánh giá của học viên, mới nhất trước."""
    if not re.fullmatch(r"\d{1,9}", id):
        return None
    course = await db.query_one("SELECT id, status, teacher_id FROM courses WHERE id=?", [id])
    if not course or (course["status"] != "active" and not can_preview_course(viewer, course)):
        return None
    is_admin = bool(viewer) and viewer["role"] == "admin"
    where, params = "r.course_id=?", [course["id"]]
    if not is_admin:
        where += " AND r.hidden=0"
    if stars:
        where += " AND r.rating=?"
        params.append(stars)
    total = (await db.query_one(f"SELECT COUNT(*) AS total FROM course_reviews r WHERE {where}", params))["total"]
    rows = await db.query(
        f"""SELECT r.id, r.rating, r.comment, r.teacher_reply, r.replied_at, r.created_at, r.updated_at, r.hidden,
                   CASE WHEN u.deleted_at IS NULL THEN u.name ELSE 'Người dùng đã xóa' END AS user_name,
                   CASE WHEN u.deleted_at IS NULL THEN u.avatar END AS user_avatar,
                   r.user_id = ? AS is_mine
            FROM course_reviews r JOIN users u ON u.id=r.user_id
            WHERE {where} ORDER BY r.created_at DESC, r.id DESC LIMIT ? OFFSET ?""",
        [viewer["id"] if viewer else 0, *params, limit_n, (page_n - 1) * limit_n])

    def shape(r):
        rest = {k: v for k, v in r.items() if k != "hidden"}
        return {**rest, "hidden": bool(r["hidden"])} if is_admin else rest
    return {
        "rows": [shape(r) for r in rows], "total": total, "page": page_n, "limit": limit_n,
        "summary": await rating_summary(course["id"]),
        "can_reply": bool(viewer) and viewer["role"] == "gv" and viewer["id"] == course["teacher_id"],
        "can_moderate": is_admin,
    }


@router.get("/api/courses/{id}/reviews")
async def course_reviews(request: Request, id: str, page: str | None = None, limit: str | None = None, rating: str | None = None):
    """?page=&limit=&rating="""
    data = await reviews_data(session.get(request).user, id, max(1, _int_or(page, 1)),
                              min(50, max(1, _int_or(limit, 10))), parse_stars(rating))
    return ok(data) if data else err("Không tìm thấy khóa học", 404)


@router.put("/api/user/courses/{id}/review")
async def save_review(request: Request, id: str):
    """Học viên viết hoặc sửa đánh giá. Body: { rating: 1–5, comment }."""
    user = security.auth_required(request)
    if not re.fullmatch(r"\d+", id):
        return err("Không tìm thấy khóa học", 404)
    b = await body(request)
    rating = b.get("rating")
    if isinstance(rating, bool) or not isinstance(rating, (int, float, str)):
        rating = None
    try:
        rating = float(rating) if rating is not None and str(rating).strip() != "" else None
    except ValueError:
        rating = None
    if rating is None or not rating.is_integer() or rating < 1 or rating > 5:
        return err("Chọn số sao từ 1 đến 5")
    rating = int(rating)
    if b.get("comment") is not None and not isinstance(b.get("comment"), str):
        return err("Nhận xét không hợp lệ")
    comment = str(b.get("comment") or "").strip() or None
    if comment and len(comment) > 2000:
        return err("Nhận xét tối đa 2000 ký tự")
    course = await db.query_one("SELECT id, title, teacher_id, status FROM courses WHERE id=?", [id])
    if not course or course["status"] != "active":
        return err("Không tìm thấy khóa học", 404)
    enroll = await db.query_one("SELECT status, progress_percent FROM enrollments WHERE user_id=? AND course_id=?", [user["id"], course["id"]])
    permission = review_permission(user, enroll)
    if not permission["allowed"]:
        return err(permission["reason"], 403)
    saved = await db.query(
        """INSERT INTO course_reviews (course_id, user_id, rating, comment) VALUES (?,?,?,?)
           ON CONFLICT (course_id, user_id) DO UPDATE SET rating=EXCLUDED.rating, comment=EXCLUDED.comment, updated_at=NOW()
           RETURNING id, (xmax = 0) AS inserted""", [course["id"], user["id"], rating, comment])
    rid, inserted = saved.rows[0]["id"], saved.rows[0]["inserted"]
    if inserted:
        await notify(course["teacher_id"], type="course_review", title=f"{user['name']} đánh giá {rating} sao khóa \"{course['title']}\"",
                     body=comment[:200] if comment else None, link=f"course-detail.html?id={course['id']}#reviews",
                     dedupe_key=f"course_review:{rid}")
    return ok({"id": rid, "created": inserted}, 201 if inserted else 200)


@router.delete("/api/user/courses/{id}/review")
async def delete_review(request: Request, id: str):
    user = security.auth_required(request)
    if not re.fullmatch(r"\d+", id):
        return err("Không tìm thấy đánh giá", 404)
    r = await db.query("DELETE FROM course_reviews WHERE course_id=? AND user_id=?", [id, user["id"]])
    return ok() if r.affected_rows else err("Không tìm thấy đánh giá", 404)


@router.put("/api/gv/reviews/{id}/reply")
async def reply_review(request: Request, id: str):
    """Giảng viên phản hồi đánh giá. Body: { reply } (rỗng = gỡ phản hồi)."""
    user = security.role_required(request, "gv")
    if not re.fullmatch(r"\d+", id):
        return err("Không tìm thấy đánh giá", 404)
    b = await body(request)
    if b.get("reply") is not None and not isinstance(b.get("reply"), str):
        return err("Phản hồi không hợp lệ")
    reply = str(b.get("reply") or "").strip() or None
    if reply and len(reply) > 2000:
        return err("Phản hồi tối đa 2000 ký tự")
    review = await db.query_one(
        """SELECT r.id, r.user_id, r.teacher_reply, c.id AS course_id, c.title
           FROM course_reviews r JOIN courses c ON c.id=r.course_id WHERE r.id=? AND c.teacher_id=?""", [id, user["id"]])
    if not review:
        return err("Không tìm thấy đánh giá", 404)
    await db.query(f"UPDATE course_reviews SET teacher_reply=?, replied_at={'NOW()' if reply else 'NULL'} WHERE id=?", [reply, review["id"]])
    if reply and not review["teacher_reply"]:
        await notify(review["user_id"], type="review_reply", title=f"Giảng viên đã phản hồi đánh giá của bạn về khóa \"{review['title']}\"",
                     body=reply[:200], link=f"course-detail.html?id={review['course_id']}#reviews", dedupe_key=f"review_reply:{review['id']}")
    return ok()


@router.put("/api/admin/reviews/{id}")
async def moderate_review(request: Request, id: str):
    """Admin ẩn hoặc hiện lại đánh giá vi phạm. Body: { hidden: true | false }."""
    security.role_required(request, "admin")
    if not re.fullmatch(r"\d+", id):
        return err("Không tìm thấy đánh giá", 404)
    hidden = (await body(request)).get("hidden")
    if not isinstance(hidden, bool):
        return err("Thiếu trạng thái ẩn/hiện")
    r = await db.query("UPDATE course_reviews SET hidden=? WHERE id=?", [1 if hidden else 0, id])
    return ok() if r.affected_rows else err("Không tìm thấy đánh giá", 404)
