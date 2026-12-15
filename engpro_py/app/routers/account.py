"""Hồ sơ, đổi mật khẩu, cài đặt, xác thực 2 lớp, xóa tài khoản (server.js: mục Profile / Cài đặt tài khoản)."""
from __future__ import annotations

import json
import os
import re
import secrets

from fastapi import APIRouter, Request

from .. import config, db, email_codes, mailer, security, session
from ..http import body, err, ok

router = APIRouter()

LANGUAGES = {"vi", "en"}  # ngôn ngữ giao diện và ngôn ngữ trợ lý AI trả lời
AVATAR_DIR = config.ROOT / "uploads" / "avatars"


def remove_avatar_file(avatar: str | None) -> None:
    if avatar and avatar.startswith("uploads/avatars/"):
        (AVATAR_DIR / os.path.basename(avatar)).unlink(missing_ok=True)


async def profile_data(user_id: int) -> dict:
    u = await db.query_one(
        """SELECT id,name,email,phone,role,avatar,bio,specialty,created_at,sound_effects,email_reminders,ai_language,ui_language,totp_enabled,
                  email_verified_at IS NOT NULL AS email_verified,
                  COALESCE(json_array_length(totp_recovery_codes::json), 0) AS recovery_codes_left
           FROM users WHERE id=?""", [user_id])
    stats = await db.query_one(
        """SELECT COUNT(*) AS total,
                  COUNT(*) FILTER (WHERE status='active')    AS active_count,
                  COUNT(*) FILTER (WHERE status='pending')   AS pending_count,
                  COUNT(*) FILTER (WHERE status='completed') AS completed_count
           FROM enrollments WHERE user_id=?""", [user_id])
    return {**(u or {}), "stats": stats}


@router.get("/api/user/profile")
async def get_profile(request: Request):
    return ok(await profile_data(security.auth_required(request)["id"]))


@router.put("/api/user/profile")
async def update_profile(request: Request):
    user = security.auth_required(request)
    b = await body(request)
    name, phone = b.get("name"), b.get("phone")
    if security.person_name_error(name):
        return err(security.person_name_error(name))
    # Giới thiệu bản thân chỉ dành cho giảng viên, hiện ở trang chi tiết khóa học
    bio = ...
    if user["role"] == "gv" and "bio" in b:
        if b["bio"] is not None and not isinstance(b["bio"], str):
            return err("Phần giới thiệu không hợp lệ")
        bio = str(b["bio"] or "").strip() or None
        if bio and len(bio) > 1000:
            return err("Phần giới thiệu tối đa 1000 ký tự")
    await db.query("UPDATE users SET name=?,phone=? WHERE id=?", [name.strip(), phone or None, user["id"]])
    if bio is not ...:
        await db.query("UPDATE users SET bio=? WHERE id=?", [bio, user["id"]])
    session.get(request)["user"]["name"] = name.strip()
    return ok({"updated": True})


@router.post("/api/user/password/send-code")
async def password_send_code(request: Request):
    """Gửi mã xác nhận đổi mật khẩu về email đã đăng ký của tài khoản."""
    me = security.auth_required(request)
    try:
        user = await db.query_one("SELECT id, name, email FROM users WHERE id=?", [me["id"]])
        issued = await email_codes.issue(user["id"], "change_password")
        if issued.get("wait_seconds"):
            w = issued["wait_seconds"]
            return err(f"Vui lòng chờ {w} giây rồi gửi lại", 429, {"wait_seconds": w})
        await mailer.send_change_password_code(user["email"], user["name"], issued["code"], email_codes.EMAIL_CODE_MINUTES)
        return ok({"cooldown": email_codes.EMAIL_CODE_COOLDOWN_S, "minutes": email_codes.EMAIL_CODE_MINUTES, "email": user["email"]})
    except Exception as e:  # noqa: BLE001
        print(e, flush=True)
        return err("Không gửi được email lúc này, vui lòng thử lại sau", 503)


@router.put("/api/user/password")
async def change_password(request: Request):
    """Body: { current_password, new_password, code } — code là mã 6 số vừa gửi về email."""
    user = security.auth_required(request)
    b = await body(request)
    current, new = b.get("current_password"), b.get("new_password")
    code = str(b.get("code") if b.get("code") is not None else "").strip()
    if not current or not new:
        return err("Thiếu thông tin")
    if security.password_error(new):
        return err(security.password_error(new))
    if new == current:
        return err("Mật khẩu mới phải khác mật khẩu hiện tại")
    if not re.fullmatch(r"\d{6}", code):
        return err("Nhập mã xác nhận 6 số được gửi tới email của bạn")
    problem = await security.verify_current_password(user["id"], current)
    if problem:
        return err("Mật khẩu hiện tại không đúng" if problem["status"] == 400 else problem["message"], problem["status"])
    # Mật khẩu hiện tại đúng rồi mới xét mã, để lượt nhập sai mã chỉ tính khi đã biết mật khẩu
    code_problem = await email_codes.check(user["id"], "change_password", code, True)
    if code_problem:
        return err(code_problem)
    await db.query("UPDATE users SET password=? WHERE id=?", [await security.hash_password(new), user["id"]])
    await security.bump_session_version(user["id"], request)  # đăng xuất các thiết bị khác, giữ thiết bị đang dùng
    return ok({"updated": True})


@router.post("/api/user/sessions/logout-others")
async def logout_others(request: Request):
    user = security.auth_required(request)
    await security.bump_session_version(user["id"], request)
    return ok()


@router.put("/api/user/settings")
async def update_settings(request: Request):
    """Một hoặc nhiều cài đặt: sound_effects, email_reminders (true/false), ai_language, ui_language ('vi' | 'en')."""
    user = security.auth_required(request)
    b = await body(request)
    fields = [k for k in ("sound_effects", "email_reminders") if k in b]
    if any(not isinstance(b[k], bool) for k in fields):
        return err("Giá trị không hợp lệ")
    langs = [k for k in ("ai_language", "ui_language") if k in b]
    if any(not isinstance(b[k], str) or b[k] not in LANGUAGES for k in langs):
        return err("Ngôn ngữ không hợp lệ")
    if not fields and not langs:
        return err("Giá trị không hợp lệ")
    sets = ", ".join(f"{k}=?" for k in fields + langs)
    values = [1 if b[k] else 0 for k in fields] + [b[k] for k in langs]
    await db.query(f"UPDATE users SET {sets} WHERE id=?", [*values, user["id"]])
    return ok()


@router.post("/api/user/2fa/setup")
async def totp_setup(request: Request):
    """Tạo khóa bí mật mới, trả mã QR để quét bằng ứng dụng Authenticator."""
    user = security.auth_required(request)
    u = await db.query_one("SELECT email, totp_enabled FROM users WHERE id=?", [user["id"]])
    if u["totp_enabled"]:
        return err("Xác thực 2 lớp đang bật")
    secret = security.new_totp_secret()
    await db.query("UPDATE users SET totp_pending_secret=? WHERE id=?", [secret, user["id"]])
    uri = security.totp_uri(secret, u["email"])
    return ok({"secret": secret, "otpauth_url": uri, "qr": security.totp_qr_data_url(uri)})


@router.post("/api/user/2fa/enable")
async def totp_enable(request: Request):
    """Xác nhận bằng mã 6 số đầu tiên, trả về mã dự phòng (chỉ hiện một lần)."""
    user = security.auth_required(request)
    u = await db.query_one("SELECT totp_enabled, totp_pending_secret FROM users WHERE id=?", [user["id"]])
    if u["totp_enabled"]:
        return err("Xác thực 2 lớp đang bật")
    if not u["totp_pending_secret"]:
        return err("Hãy bắt đầu thiết lập lại")
    if not security.verify_totp(u["totp_pending_secret"], (await body(request)).get("code")):
        return err("Mã không đúng. Kiểm tra lại mã trong ứng dụng Authenticator")
    codes = security.new_recovery_codes()
    await db.query(
        """UPDATE users SET totp_enabled=1, totp_secret=totp_pending_secret, totp_pending_secret=NULL, totp_recovery_codes=?
           WHERE id=?""",
        [json.dumps([security.hash_recovery_code(c) for c in codes], separators=(",", ":")), user["id"]])
    return ok({"recovery_codes": codes})


@router.post("/api/user/2fa/disable")
async def totp_disable(request: Request):
    user = security.auth_required(request)
    problem = await security.verify_current_password(user["id"], (await body(request)).get("password"))
    if problem:
        return err(problem["message"], problem["status"])
    await db.query(
        "UPDATE users SET totp_enabled=0, totp_secret=NULL, totp_pending_secret=NULL, totp_recovery_codes=NULL WHERE id=?",
        [user["id"]])
    return ok()


@router.delete("/api/user/account")
async def delete_account(request: Request):
    """Học viên tự xóa tài khoản: xóa thông tin cá nhân, giữ lịch sử học tập và thanh toán ở dạng ẩn danh."""
    user = security.role_required(request, "user")
    problem = await security.verify_current_password(user["id"], (await body(request)).get("password"))
    if problem:
        return err(problem["message"], problem["status"])
    u = await db.query_one("SELECT avatar FROM users WHERE id=?", [user["id"]])
    random_hash = await security.hash_password(secrets.token_hex(32), rounds=10)
    await db.query(
        """UPDATE users SET name='Người dùng đã xóa', email='deleted-' || id || '@engpro.invalid', password=?,
             phone=NULL, avatar=NULL, cv_url=NULL, status='locked', totp_enabled=0, totp_secret=NULL,
             totp_pending_secret=NULL, totp_recovery_codes=NULL, deleted_at=NOW(), session_version=session_version+1
           WHERE id=?""", [random_hash, user["id"]])
    for table in ("notifications", "course_reviews", "writing_submissions", "ai_insights"):
        await db.query(f"DELETE FROM {table} WHERE user_id=?", [user["id"]])
    remove_avatar_file(u and u["avatar"])
    await session.get(request).destroy()
    return ok()


# ── Ảnh đại diện ──────────────────────────────────────────────
AVATAR_MAX_BYTES = 2 * 1024 * 1024


def detect_image_ext(buf: bytes | None) -> str | None:
    """Nhận diện định dạng theo các byte đầu file, không tin tên file hay kiểu do trình duyệt gửi."""
    if not buf or len(buf) < 12:
        return None
    if buf[:3] == b"\xff\xd8\xff":
        return ".jpg"
    if buf[:8] == b"\x89PNG\r\n\x1a\n":
        return ".png"
    if buf[:4] == b"RIFF" and buf[8:12] == b"WEBP":
        return ".webp"
    return None


@router.post("/api/user/avatar")
async def upload_avatar(request: Request):
    """Form-data: avatar=<ảnh JPG, PNG hoặc WebP>, tối đa 2 MB."""
    from ..files import get_file, now_ms, rand36
    user = security.auth_required(request)
    file = await get_file(request, "avatar")
    data = await file.read(AVATAR_MAX_BYTES + 1) if file else None
    if data is not None and len(data) > AVATAR_MAX_BYTES:
        return err("Ảnh vượt quá dung lượng cho phép (2 MB)", 413)
    ext = detect_image_ext(data)
    if not ext:
        return err("Chỉ chấp nhận ảnh JPG, PNG hoặc WebP")
    filename = f"u{user['id']}_{now_ms()}_{rand36()}{ext}"
    try:
        AVATAR_DIR.mkdir(parents=True, exist_ok=True)
        (AVATAR_DIR / filename).write_bytes(data)
        old = await db.query_one("SELECT avatar FROM users WHERE id=?", [user["id"]])
        avatar = "uploads/avatars/" + filename
        await db.query("UPDATE users SET avatar=? WHERE id=?", [avatar, user["id"]])
        remove_avatar_file(old and old["avatar"])
    except Exception:
        (AVATAR_DIR / filename).unlink(missing_ok=True)
        raise
    return ok({"avatar": avatar})


@router.delete("/api/user/avatar")
async def delete_avatar(request: Request):
    user = security.auth_required(request)
    old = await db.query_one("SELECT avatar FROM users WHERE id=?", [user["id"]])
    await db.query("UPDATE users SET avatar=NULL WHERE id=?", [user["id"]])
    remove_avatar_file(old and old["avatar"])
    return ok()
