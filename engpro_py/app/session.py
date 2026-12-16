"""Phiên đăng nhập lưu trong bảng user_sessions, tương thích với express-session + connect-pg-simple.

Cookie `connect.sid` = "s:" + sid + "." + HMAC-SHA256(sid, SESSION_SECRET) (base64, bỏ dấu =), giống thư viện
cookie-signature của Node; nội dung phiên lưu dạng JSON cùng khóa "cookie" như bản Node. Nhờ vậy phiên tạo
ở bản Node dùng tiếp được ở bản Python và ngược lại: chuyển máy chủ không làm người dùng bị đăng xuất.

Hành vi giữ như bản cũ: chỉ lưu phiên khi có dữ liệu (saveUninitialized: false), gia hạn mỗi lần dùng
(rolling: true), sống 1 ngày, cookie HttpOnly + SameSite=Lax (+ Secure khi chạy HTTPS).
"""
from __future__ import annotations

import base64
import hashlib
import hmac
import json
import secrets
from datetime import datetime, timedelta, timezone
from urllib.parse import quote, unquote

from fastapi import Request

from . import config, db

COOKIE_NAME = "connect.sid"
MAX_AGE_MS = 86_400_000  # 1 ngày


def sign(sid: str) -> str:
    mac = hmac.new(config.SESSION_SECRET.encode(), sid.encode(), hashlib.sha256).digest()
    return "s:" + sid + "." + base64.b64encode(mac).decode().rstrip("=")


def unsign(cookie_value: str) -> str | None:
    value = unquote(cookie_value or "")
    if not value.startswith("s:") or "." not in value:
        return None
    sid = value[2:value.rindex(".")]
    return sid if hmac.compare_digest(sign(sid), value) else None


class Session(dict):
    """req.session của Express. Dùng như dict; regenerate()/destroy() là thao tác bất đồng bộ."""

    def __init__(self, sid: str | None, data: dict | None = None):
        super().__init__(data or {})
        self.sid = sid
        self.destroyed = False
        self._snapshot = self._dump()

    def _dump(self) -> str:
        return json.dumps(self, sort_keys=True, default=str)

    @property
    def modified(self) -> bool:
        return self._dump() != self._snapshot

    @property
    def user(self) -> dict | None:
        return self.get("user")

    async def regenerate(self) -> None:
        """Bỏ phiên cũ, cấp mã phiên mới rỗng (chống chiếm phiên khi đăng nhập)."""
        if self.sid:
            await db.query("DELETE FROM user_sessions WHERE sid=?", [self.sid])
        self.clear()
        self.sid = None
        self._snapshot = self._dump()

    async def destroy(self) -> None:
        if self.sid:
            await db.query("DELETE FROM user_sessions WHERE sid=?", [self.sid])
        self.clear()
        self.sid = None
        self.destroyed = True


def get(request: Request) -> Session:
    return request.state.session


async def load(request: Request) -> Session:
    sid = unsign(request.cookies.get(COOKIE_NAME, ""))
    if sid:
        row = await db.query_one("SELECT sess FROM user_sessions WHERE sid=? AND expire >= NOW()", [sid])
        if row:
            data = row["sess"] if isinstance(row["sess"], dict) else json.loads(row["sess"])
            data.pop("cookie", None)
            return Session(sid, data)
    return Session(None)


async def validate_user(session: Session) -> None:
    """Tài khoản bị khóa, bị xóa, đổi vai trò hoặc đã "đăng xuất các thiết bị" thì bỏ phiên này."""
    user = session.user
    if not user:
        return
    u = await db.query_one("SELECT role, status, deleted_at, session_version FROM users WHERE id=?", [user.get("id")])
    valid = (u and not u["deleted_at"] and u["status"] != "locked" and u["role"] == user.get("role")
             and (u["session_version"] or 0) == (user.get("sv") or 0))
    if not valid:
        await session.regenerate()


async def save(request: Request, response) -> None:
    session: Session = request.state.session
    if session.destroyed or not session:
        if session.sid and not session.destroyed:  # phiên đã có nhưng giờ rỗng: xóa khỏi kho
            await db.query("DELETE FROM user_sessions WHERE sid=?", [session.sid])
        return
    secure = request.url.scheme == "https"
    expires = datetime.now(timezone.utc) + timedelta(milliseconds=MAX_AGE_MS)
    sess = dict(session)
    sess["cookie"] = {
        "originalMaxAge": MAX_AGE_MS,
        "expires": expires.strftime("%Y-%m-%dT%H:%M:%S.") + f"{expires.microsecond // 1000:03d}Z",
        "secure": secure, "httpOnly": True, "path": "/", "sameSite": "lax",
    }
    data = json.dumps(sess, default=str, ensure_ascii=False)
    if not session.sid:
        session.sid = secrets.token_urlsafe(24)
        await db.query("INSERT INTO user_sessions (sid, sess, expire) VALUES (?, ?::json, NOW() + INTERVAL '1 day')", [session.sid, data])
    else:
        # Phiên đã có thì chỉ UPDATE: nếu một yêu cầu khác vừa đăng xuất (xóa phiên) trong lúc yêu cầu này đang chạy,
        # không được ghi lại làm phiên sống dậy.
        if session.modified:
            res = await db.query("UPDATE user_sessions SET sess=?::json, expire=NOW() + INTERVAL '1 day' WHERE sid=?", [data, session.sid])
        else:
            res = await db.query("UPDATE user_sessions SET expire=NOW() + INTERVAL '1 day' WHERE sid=?", [session.sid])
        if not res.affected_rows:
            return
    response.set_cookie(
        COOKIE_NAME, quote(sign(session.sid), safe=""), max_age=MAX_AGE_MS // 1000,
        expires=expires, path="/", httponly=True, samesite="lax", secure=secure,
    )


async def prune_expired() -> None:
    await db.query("DELETE FROM user_sessions WHERE expire < NOW()")
