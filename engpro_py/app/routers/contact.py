"""Liên hệ trung tâm: khách gửi tin nhắn, admin trả lời, học viên hỏi thêm (server.js: mục LIÊN HỆ)."""
from __future__ import annotations

import re
import time

from fastapi import APIRouter, Request

from .. import db, mailer, security, session
from ..http import body, client_ip, err, ok, site_origin
from ..notify import notify, notify_admins

router = APIRouter()

CONTACT_TOPICS = {
    "account": "Tài khoản, đăng nhập", "course": "Khóa học, bài học", "payment": "Thanh toán",
    "technical": "Lỗi kỹ thuật", "other": "Khác",
}
CONTACT_REPLY_MAX = 3000


def _short(text: str) -> str:
    return text[:117] + "..." if len(text) > 120 else text


def _reply_text(b: dict) -> str:
    return str(b.get("content") or "").replace("\r", "").strip()


def _now_ms() -> int:
    return int(time.time() * 1000)


async def contact_replies(message_ids: list[int]) -> dict:
    """Các lượt trả lời của nhiều tin nhắn, gom theo id tin nhắn."""
    if not message_ids:
        return {}
    rows = await db.query(
        """SELECT r.id, r.message_id, r.is_staff, r.content, r.created_at, u.name AS author_name
           FROM contact_replies r LEFT JOIN users u ON u.id=r.user_id
           WHERE r.message_id IN (?) ORDER BY r.created_at, r.id""", [message_ids])
    grouped: dict = {}
    for r in rows:
        grouped.setdefault(r["message_id"], []).append({**r, "is_staff": bool(r["is_staff"])})
    return grouped


@router.post("/api/contact")
async def send_contact(request: Request):
    """Body: { name, email, topic, message, website (ô bẫy, người thật để trống) }."""
    b = await body(request)
    sess_user = session.get(request).user
    # Đã đăng nhập thì lấy họ tên, email từ tài khoản; khách thì dùng thông tin tự nhập
    account = await db.query_one("SELECT name, email FROM users WHERE id=?", [sess_user["id"]]) if sess_user else None
    name = str(account["name"] if account else (b.get("name") if b.get("name") is not None else "")).strip()
    email = str(account["email"] if account else (b.get("email") if b.get("email") is not None else "")).strip().lower()
    topic = b.get("topic") if b.get("topic") in CONTACT_TOPICS else "other"
    message = str(b.get("message") or "").strip()
    if b.get("website"):
        return ok()  # máy gửi thư rác điền cả ô ẩn: bỏ qua nhưng vẫn báo thành công
    if not name or len(name) > 100:
        return err("Vui lòng nhập họ tên (tối đa 100 ký tự)")
    if not re.fullmatch(r"\S+@\S+\.\S+", email) or len(email) > 150:
        return err("Email không hợp lệ")
    if len(message) < 10:
        return err("Nội dung cần ít nhất 10 ký tự")
    if len(message) > 3000:
        return err("Nội dung tối đa 3000 ký tự")
    if security.rate_limited("contact:" + client_ip(request), 5, 60 * 60 * 1000):
        return err("Bạn đã gửi nhiều tin nhắn, vui lòng thử lại sau", 429)
    await db.query("INSERT INTO contact_messages (user_id, name, email, topic, message) VALUES (?,?,?,?,?)",
                   [sess_user["id"] if sess_user else None, name, email, topic, message])
    mailer.send_later(mailer.send_contact_notice({"name": name, "email": email, "message": message,
                                                  "topic_label": CONTACT_TOPICS[topic]}),
                      "Không gửi được email thông báo liên hệ")
    await notify_admins(type="contact_new", title=f"Tin nhắn liên hệ mới từ {name}", body=_short(message),
                        link="dashboard-admin.html#contact", dedupe_key=f"contact_new:{_now_ms()}:{email}")
    return ok(None, 201)


@router.get("/api/admin/contact-messages")
async def admin_list(request: Request, status: str | None = None):
    security.role_required(request, "admin")
    status = status if status in ("new", "done") else None
    rows = await db.query(
        f"""SELECT id, user_id, name, email, topic, message, status, handled_at, created_at
            FROM contact_messages {'WHERE status=?' if status else ''} ORDER BY created_at DESC LIMIT 200""",
        [status] if status else [])
    unread = (await db.query_one("SELECT COUNT(*) AS unread FROM contact_messages WHERE status='new'"))["unread"]
    replies = await contact_replies([r["id"] for r in rows])
    return ok({"items": [{**r, "topic_label": CONTACT_TOPICS.get(r["topic"]), "replies": replies.get(r["id"], [])} for r in rows],
               "unread": unread})


@router.post("/api/admin/contact-messages/{id}/reply")
async def admin_reply(request: Request, id: str):
    """Trung tâm trả lời ngay trên web; người gửi nhận thông báo và email, tin nhắn chuyển sang đã xử lý."""
    admin = security.role_required(request, "admin")
    content = _reply_text(await body(request))
    if len(content) < 2:
        return err("Nội dung trả lời còn trống")
    if len(content) > CONTACT_REPLY_MAX:
        return err(f"Trả lời tối đa {CONTACT_REPLY_MAX} ký tự")
    msg = await db.query_one("SELECT * FROM contact_messages WHERE id=?", [id])
    if not msg:
        return err("Không tìm thấy tin nhắn", 404)
    await db.query("INSERT INTO contact_replies (message_id, user_id, is_staff, content) VALUES (?,?,1,?)", [msg["id"], admin["id"], content])
    await db.query("UPDATE contact_messages SET status='done', handled_at=NOW() WHERE id=?", [msg["id"]])
    if msg["user_id"]:
        await notify(msg["user_id"], type="contact_reply", title="Trung tâm đã trả lời tin nhắn liên hệ của bạn",
                     body=_short(content), link=f"contact.html#ticket-{msg['id']}",
                     dedupe_key=f"contact_reply:{msg['id']}:{_now_ms()}")
    mailer.send_later(mailer.send_contact_reply(msg["email"], msg["name"], {
        "reply": content, "original": msg["message"], "has_account": bool(msg["user_id"]),
        "link": f"{site_origin(request)}/pages/contact.html#ticket-{msg['id']}",
    }), "Không gửi được email trả lời liên hệ")
    return ok(None, 201)


@router.get("/api/user/contact-messages")
async def user_list(request: Request):
    user = security.auth_required(request)
    rows = await db.query(
        """SELECT id, topic, message, status, created_at FROM contact_messages
           WHERE user_id=? ORDER BY created_at DESC LIMIT 50""", [user["id"]])
    replies = await contact_replies([r["id"] for r in rows])
    return ok([{**r, "topic_label": CONTACT_TOPICS.get(r["topic"]), "replies": replies.get(r["id"], [])} for r in rows])


@router.post("/api/user/contact-messages/{id}/reply")
async def user_reply(request: Request, id: str):
    """Người gửi hỏi thêm trong cùng cuộc trao đổi."""
    user = security.auth_required(request)
    content = _reply_text(await body(request))
    if len(content) < 2:
        return err("Nội dung còn trống")
    if len(content) > CONTACT_REPLY_MAX:
        return err(f"Tối đa {CONTACT_REPLY_MAX} ký tự")
    if security.rate_limited(f"contact-reply:{user['id']}", 20, 60 * 60 * 1000):
        return err("Bạn gửi quá nhanh, thử lại sau ít phút nhé", 429)
    msg = await db.query_one("SELECT id FROM contact_messages WHERE id=? AND user_id=?", [id, user["id"]])
    if not msg:
        return err("Không tìm thấy tin nhắn", 404)
    await db.query("INSERT INTO contact_replies (message_id, user_id, is_staff, content) VALUES (?,?,0,?)", [msg["id"], user["id"], content])
    await db.query("UPDATE contact_messages SET status='new', handled_at=NULL WHERE id=?", [msg["id"]])  # cần trung tâm xem lại
    await notify_admins(type="contact_followup", title=f"{user['name']} hỏi thêm trong tin nhắn liên hệ", body=_short(content),
                        link="dashboard-admin.html#contact", dedupe_key=f"contact_followup:{msg['id']}:{_now_ms()}")
    return ok(None, 201)


@router.put("/api/admin/contact-messages/{id}")
async def admin_set_status(request: Request, id: str):
    security.role_required(request, "admin")
    status = (await body(request)).get("status")
    if status not in ("new", "done"):
        return err("Trạng thái không hợp lệ")
    r = await db.query(f"UPDATE contact_messages SET status=?, handled_at={'NOW()' if status == 'done' else 'NULL'} WHERE id=?",
                       [status, id])
    if not r.affected_rows:
        return err("Không tìm thấy tin nhắn", 404)
    return ok()
