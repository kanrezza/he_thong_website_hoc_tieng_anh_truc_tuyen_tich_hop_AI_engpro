"""Admin: số việc chờ xử lý và duyệt đăng ký học viên."""
from __future__ import annotations

from fastapi import APIRouter, Request

from .. import db, security
from ..http import body, err, ok
from ..notify import notify

router = APIRouter()


@router.get("/api/admin/pending-counts")
async def pending_counts(request: Request):
    """Số việc đang chờ admin xử lý, hiện thành con số trên menu bên trái."""
    security.role_required(request, "admin")
    counts = await db.query_one("""
        SELECT (SELECT COUNT(*) FROM courses          WHERE status='pending') AS courses,
               (SELECT COUNT(*) FROM enrollments      WHERE status='pending') AS enrollments,
               (SELECT COUNT(*) FROM contact_messages WHERE status='new')     AS contact""")
    return ok(counts)


@router.get("/api/admin/enrollments")
async def list_enrollments(request: Request, status: str | None = None):
    security.role_required(request, "admin")
    sql = """
      SELECT e.id, e.status, e.enrolled_at,
             u.id AS user_id, u.name AS user_name, u.email AS user_email,
             c.id AS course_id, c.title AS course_title, c.price,
             cat.name AS category_name,
             (SELECT status FROM payments WHERE enrollment_id=e.id ORDER BY created_at DESC LIMIT 1) AS vnpay_status
      FROM enrollments e
      JOIN users    u   ON u.id  = e.user_id
      JOIN courses  c   ON c.id  = e.course_id
      LEFT JOIN categories cat ON cat.id = c.category_id"""
    params = []
    if status:
        sql += " WHERE e.status=?"
        params.append(status)
    sql += " ORDER BY e.enrolled_at DESC"
    return ok(await db.query(sql, params))


@router.put("/api/admin/enrollments/{id}")
async def review_enrollment(request: Request, id: str):
    """Body: { action: 'approve' | 'reject' }."""
    security.role_required(request, "admin")
    action = (await body(request)).get("action")
    if action not in ("approve", "reject"):
        return err("Action không hợp lệ")
    new_status = "active" if action == "approve" else "rejected"
    before = await db.query_one(
        """SELECT e.id, e.user_id, e.status, c.id AS course_id, c.title
           FROM enrollments e JOIN courses c ON c.id = e.course_id WHERE e.id=?""", [id])
    if not before:
        return err("Không tìm thấy đăng ký", 404)
    # Chỉ duyệt đăng ký đang chờ (hoặc kích hoạt lại đăng ký đã từ chối); không hạ cấp học viên đang học hay đã hoàn thành
    allowed_from = ["pending", "rejected", "active"] if action == "approve" else ["pending", "rejected"]
    if before["status"] not in allowed_from:
        return err("Học viên đã hoàn thành khóa học này" if before["status"] == "completed"
                   else "Học viên đang học, không từ chối được đăng ký", 409)
    # Lần đầu kích hoạt thì ghi lại thời điểm: hạn nộp bài hằng tuần của học viên tính từ đây
    r = await db.query(
        """UPDATE enrollments SET status=?,
             activated_at = CASE WHEN ? = 'active' THEN COALESCE(activated_at, NOW()) ELSE activated_at END
           WHERE id=?""", [new_status, new_status, id])
    if r.affected_rows == 0:
        return err("Không tìm thấy đăng ký", 404)
    if before["status"] != new_status:
        if new_status == "active":
            await notify(before["user_id"], type="enroll_active", title=f"Chào mừng bạn đến với khóa {before['title']}!",
                         body="Khóa học đã được kích hoạt. Bắt đầu bài học đầu tiên ngay nhé.",
                         link=f"course-learn.html?id={before['course_id']}", dedupe_key=f"enroll_active:{before['id']}")
        else:
            await notify(before["user_id"], type="enroll_rejected", title=f"Đăng ký khóa {before['title']} chưa được duyệt",
                         body="Nếu bạn đã chuyển khoản, hãy liên hệ trung tâm để được hỗ trợ.", link="purchases.html")
    return ok({"updated": True, "status": new_status})
