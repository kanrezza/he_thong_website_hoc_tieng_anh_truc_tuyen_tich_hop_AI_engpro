"""Mã 6 số gửi qua email: quên mật khẩu, xác nhận email, đổi mật khẩu (chuyển từ server.js)."""
from __future__ import annotations

import hashlib
import hmac
import math
import re
import secrets

from . import db, mailer

EMAIL_CODE_MINUTES = 15       # mã hết hạn sau 15 phút
EMAIL_CODE_MAX_ATTEMPTS = 5   # nhập sai 5 lần thì mã bị khóa
EMAIL_CODE_COOLDOWN_S = 60    # phải chờ 60 giây mới gửi lại mã
EMAIL_CODE_PER_HOUR = 5       # tối đa 5 mã mỗi giờ cho một tài khoản


def hash_code(user_id: int, purpose: str, code: str) -> str:
    return hashlib.sha256(f"{purpose}:{user_id}:{code}".encode()).hexdigest()


async def issue(user_id: int, purpose: str) -> dict:
    """Tạo mã mới (mã cũ chưa dùng bị vô hiệu). Trả {"code"} hoặc {"wait_seconds"} khi gửi quá dày."""
    stat = await db.query_one(
        """SELECT COUNT(*) FILTER (WHERE created_at > NOW() - INTERVAL '1 hour') AS last_hour,
                  EXTRACT(EPOCH FROM NOW() - MAX(created_at)) AS since_last
           FROM email_codes WHERE user_id=? AND purpose=?""",
        [user_id, purpose],
    )
    if stat["since_last"] is not None and stat["since_last"] < EMAIL_CODE_COOLDOWN_S:
        return {"wait_seconds": math.ceil(EMAIL_CODE_COOLDOWN_S - stat["since_last"])}
    if stat["last_hour"] >= EMAIL_CODE_PER_HOUR:
        return {"wait_seconds": 60 * 60}
    code = f"{secrets.randbelow(1_000_000):06d}"
    await db.query("UPDATE email_codes SET used_at=NOW() WHERE user_id=? AND purpose=? AND used_at IS NULL", [user_id, purpose])
    await db.query(
        f"""INSERT INTO email_codes (user_id, purpose, code_hash, expires_at)
            VALUES (?,?,?, NOW() + INTERVAL '{EMAIL_CODE_MINUTES} minutes')""",
        [user_id, purpose, hash_code(user_id, purpose, code)],
    )
    return {"code": code}


async def check(user_id: int, purpose: str, value, consume: bool) -> str | None:
    """Kiểm tra mã. consume=True thì đánh dấu đã dùng khi đúng. Trả None nếu đúng, ngược lại là câu báo lỗi."""
    expired_msg = "Mã không đúng hoặc đã hết hạn. Hãy yêu cầu mã mới"
    locked_msg = "Bạn đã nhập sai quá nhiều lần. Hãy yêu cầu mã mới"
    row = await db.query_one(
        """SELECT id, code_hash, attempts, expires_at < NOW() AS expired FROM email_codes
           WHERE user_id=? AND purpose=? AND used_at IS NULL ORDER BY created_at DESC LIMIT 1""",
        [user_id, purpose],
    )
    if not row or row["expired"]:
        return expired_msg
    # Giữ trước một lượt thử (cộng ngay trong CSDL) để nhiều yêu cầu cùng lúc cũng không đoán quá số lần cho phép
    reserved = await db.query(
        "UPDATE email_codes SET attempts=attempts+1 WHERE id=? AND attempts < ? RETURNING attempts",
        [row["id"], EMAIL_CODE_MAX_ATTEMPTS],
    )
    if not reserved.affected_rows:
        return locked_msg
    code = re.sub(r"\s", "", "" if value is None else str(value))
    valid = bool(re.fullmatch(r"\d{6}", code)) and hmac.compare_digest(
        hash_code(user_id, purpose, code), row["code_hash"].strip())
    if not valid:
        left = EMAIL_CODE_MAX_ATTEMPTS - reserved.rows[0]["attempts"]
        return f"Mã không đúng (còn {left} lần thử)" if left > 0 else locked_msg
    if consume:
        used = await db.query("UPDATE email_codes SET used_at=NOW() WHERE id=? AND used_at IS NULL", [row["id"]])
        if not used.affected_rows:
            return expired_msg
    else:
        await db.query("UPDATE email_codes SET attempts=attempts-1 WHERE id=?", [row["id"]])  # nhập đúng thì không tính lượt
    return None


async def send_verify_email_code(user: dict) -> dict:
    issued = await issue(user["id"], "verify_email")
    if issued.get("code"):
        await mailer.send_verify_code(user["email"], user["name"], issued["code"], EMAIL_CODE_MINUTES)
    return issued
