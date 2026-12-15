"""Phân quyền, mật khẩu, xác thực 2 lớp, đếm lần nhập sai và giới hạn tần suất (chuyển từ server.js)."""
from __future__ import annotations

import hashlib
import json
import math
import re
import secrets
import time

import bcrypt
import pyotp
import segno
from fastapi import Request
from starlette.concurrency import run_in_threadpool

from . import db, session
from .http import HTTPError


# ── Phân quyền ────────────────────────────────────────────────
def auth_required(request: Request) -> dict:
    user = session.get(request).user
    if not user:
        raise HTTPError("Chưa đăng nhập", 401)
    return user


def role_required(request: Request, roles: str | list[str]) -> dict:
    user = auth_required(request)
    allowed = roles if isinstance(roles, list) else [roles]
    if user.get("role") not in allowed:
        raise HTTPError("Không có quyền truy cập", 403)
    return user


# ── Kiểm tra dữ liệu ──────────────────────────────────────────
def person_name_error(name) -> str | None:
    value = str(name if name is not None else "").strip()
    if not value:
        return "Vui lòng nhập họ và tên"
    if len(value) > 100:
        return "Họ tên tối đa 100 ký tự"
    if re.search(r"[<>]", value):
        return "Họ tên không được chứa ký tự < hoặc >"
    return None


def password_error(password) -> str | None:
    """Mật khẩu từ 8 đến 72 byte: bcrypt chỉ dùng 72 byte đầu nên dài hơn cũng không an toàn hơn."""
    if not isinstance(password, str) or len(password) < 8:
        return "Mật khẩu phải có ít nhất 8 ký tự"
    if len(password.encode("utf-8")) > 72:
        return "Mật khẩu tối đa 72 ký tự"
    return None


# ── bcrypt (chạy trong threadpool để không chặn vòng lặp sự kiện) ──
def _pw_bytes(password: str) -> bytes:
    return str(password).encode("utf-8")[:72]  # Node bcrypt cũng chỉ dùng 72 byte đầu


async def hash_password(password: str, rounds: int = 12) -> str:
    hashed = await run_in_threadpool(bcrypt.hashpw, _pw_bytes(password), bcrypt.gensalt(rounds))
    return hashed.decode()


async def check_password_hash(password: str, hashed: str | None) -> bool:
    if not password or not hashed:
        return False
    # PHP dùng $2y$, bcrypt dùng $2b$: hai tiền tố tương đương
    target = re.sub(r"^\$2y\$", "$2b$", hashed).encode()
    try:
        return await run_in_threadpool(bcrypt.checkpw, _pw_bytes(password), target)
    except ValueError:
        return False


# ── Xác thực 2 lớp (TOTP) ─────────────────────────────────────
TOTP_ISSUER = "EngPro"
TOTP_PENDING_MS = 5 * 60 * 1000   # có 5 phút để nhập mã sau khi nhập đúng mật khẩu
TOTP_MAX_ATTEMPTS = 5


def new_totp_secret() -> str:
    return pyotp.random_base32(32)  # 20 byte như Secret({ size: 20 }) của otpauth


def totp_uri(secret: str, label: str) -> str:
    return pyotp.TOTP(secret, digits=6, interval=30).provisioning_uri(name=label, issuer_name=TOTP_ISSUER)


def totp_qr_data_url(uri: str) -> str:
    return segno.make(uri, error="m").png_data_uri(scale=5, border=1)


def verify_totp(secret: str | None, code) -> bool:
    """Chấp nhận lệch 1 bước (±30 giây) vì đồng hồ điện thoại có thể lệch."""
    token = re.sub(r"\s", "", str(code or ""))
    return bool(secret) and bool(re.fullmatch(r"\d{6}", token)) and pyotp.TOTP(secret).verify(token, valid_window=1)


def hash_recovery_code(code) -> str:
    return hashlib.sha256(str(code).strip().lower().encode()).hexdigest()


def new_recovery_codes() -> list[str]:
    """8 mã dự phòng dạng xxxx-xxxx, mỗi mã dùng được một lần khi mất điện thoại."""
    out = []
    for _ in range(8):
        h = secrets.token_hex(4)
        out.append(h[:4] + "-" + h[4:])
    return out


def parse_json_array(text) -> list:
    try:
        value = json.loads(text) if isinstance(text, str) else text
        return value if isinstance(value, list) else []
    except (TypeError, ValueError):
        return []


# ── Đếm lần nhập sai (mật khẩu, mã 2 lớp), lưu trong bộ nhớ ──
FAILURE_WINDOW_MS = 15 * 60 * 1000
LOGIN_MAX_PER_ACCOUNT = 5    # sai 5 lần với một tài khoản từ một IP → chờ
LOGIN_MAX_PER_IP = 30        # sai 30 lần từ một IP (thử nhiều tài khoản) → chờ
PASSWORD_CHECK_MAX = 5       # nhập sai mật khẩu hiện tại khi đổi mật khẩu, tắt 2 lớp, xóa tài khoản
TOTP_MAX_PER_ACCOUNT = 10    # sai mã 2 lớp của một tài khoản (tính cả các lần đăng nhập lại)

_failures: dict[str, list[float]] = {}


def _now_ms() -> float:
    return time.time() * 1000


def recent_failures(key: str) -> list[float]:
    now = _now_ms()
    items = [t for t in _failures.get(key, []) if now - t < FAILURE_WINDOW_MS]
    if items:
        _failures[key] = items
    else:
        _failures.pop(key, None)
    return items


def record_failure(*keys: str) -> None:
    for key in keys:
        _failures[key] = recent_failures(key) + [_now_ms()]


def clear_failures(*keys: str) -> None:
    for key in keys:
        _failures.pop(key, None)


def locked_minutes(limits: list[tuple[str, int]]) -> int:
    """Số phút phải chờ nếu một trong các khóa đã sai quá số lần cho phép, ngược lại 0."""
    for key, max_count in limits:
        items = recent_failures(key)
        if len(items) >= max_count:
            return max(1, math.ceil((items[0] + FAILURE_WINDOW_MS - _now_ms()) / 60000))
    return 0


# ── Giới hạn số lần gọi theo khóa (ví dụ IP) ─────────────────
_buckets: dict[str, list[float]] = {}


def rate_limited(key: str, max_count: int, window_ms: int) -> bool:
    now = _now_ms()
    hits = [t for t in _buckets.get(key, []) if now - t < window_ms]
    hits.append(now)
    _buckets[key] = hits
    return len(hits) > max_count


def prune_memory() -> None:
    """Chạy định kỳ 10 phút một lần: dọn các khóa đã hết hạn."""
    for key in list(_failures):
        recent_failures(key)
    now = _now_ms()
    for key, hits in list(_buckets.items()):
        if not any(now - t < 60 * 60 * 1000 for t in hits):
            _buckets.pop(key, None)


# ── Kiểm tra mật khẩu hiện tại cho thao tác nhạy cảm ──────────
async def check_password(user_id: int, password) -> bool:
    u = await db.query_one("SELECT password FROM users WHERE id=?", [user_id])
    return bool(u) and bool(password) and await check_password_hash(str(password), u["password"])


async def verify_current_password(user_id: int, password) -> dict | None:
    """Có giới hạn số lần sai. Trả None nếu đúng, ngược lại {status, message}."""
    key = f"password-check:{user_id}"
    wait = locked_minutes([(key, PASSWORD_CHECK_MAX)])
    if wait:
        return {"status": 429, "message": f"Bạn đã nhập sai mật khẩu nhiều lần. Vui lòng thử lại sau {wait} phút."}
    if await check_password(user_id, password):
        clear_failures(key)
        return None
    record_failure(key)
    return {"status": 400, "message": "Mật khẩu không đúng"}


async def bump_session_version(user_id: int, request: Request | None = None) -> None:
    """Mọi phiên đang đăng nhập của tài khoản hết hiệu lực; giữ phiên hiện tại nếu truyền request."""
    r = await db.query("UPDATE users SET session_version = session_version + 1 WHERE id=? RETURNING session_version", [user_id])
    if request is not None:
        sess = session.get(request)
        if sess.user and r.rows:
            sess["user"]["sv"] = r.rows[0]["session_version"]
