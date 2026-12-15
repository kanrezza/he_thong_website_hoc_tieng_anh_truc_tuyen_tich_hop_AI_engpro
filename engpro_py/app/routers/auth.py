"""Đăng nhập, xác thực 2 lớp, đăng ký, quên mật khẩu, xác nhận email (server.js: mục AUTH)."""
from __future__ import annotations

import json
import os
import random
import re
import string
import time

from fastapi import APIRouter, Request, UploadFile

from .. import config, db, email_codes, mailer, security, session
from ..http import body, client_ip, err, ok
from ..security import (LOGIN_MAX_PER_ACCOUNT, LOGIN_MAX_PER_IP, TOTP_MAX_ATTEMPTS, TOTP_MAX_PER_ACCOUNT,
                        TOTP_PENDING_MS)

router = APIRouter()

REDIRECTS = {"admin": "dashboard-admin.html", "gv": "dashboard-gv.html", "user": "../index.html"}


async def complete_login(request: Request, user: dict, extra: dict | None = None):
    sess = session.get(request)
    await sess.regenerate()
    # sv: phiên bản phiên của tài khoản lúc đăng nhập; đổi mật khẩu / đăng xuất thiết bị khác làm phiên cũ hết hiệu lực
    sess["user"] = {"id": user["id"], "name": user["name"], "email": user["email"], "role": user["role"],
                    "sv": user["session_version"] or 0}
    public_user = {k: v for k, v in sess["user"].items() if k != "sv"}
    return ok({"user": public_user, "redirect": REDIRECTS.get(user["role"], "../index.html"), **(extra or {})})


@router.post("/api/auth/login")
async def login(request: Request):
    b = await body(request)
    email, password = b.get("email"), b.get("password")
    if not isinstance(email, str) or not isinstance(password, str) or not email or not password:
        return err("Vui lòng nhập email và mật khẩu")
    normalized = email.lower().strip()
    ip = client_ip(request)
    account_key, ip_key = f"login:{ip}:{normalized}", f"login-ip:{ip}"
    wait = security.locked_minutes([(account_key, LOGIN_MAX_PER_ACCOUNT), (ip_key, LOGIN_MAX_PER_IP)])
    if wait:
        return err(f"Bạn đã nhập sai quá nhiều lần. Vui lòng thử lại sau {wait} phút hoặc dùng Quên mật khẩu.", 429)
    user = await db.query_one(
        "SELECT id,name,email,password,role,status,totp_enabled,session_version FROM users WHERE email=? LIMIT 1",
        [normalized])
    if not user or not await security.check_password_hash(password, user["password"]):
        security.record_failure(account_key, ip_key)
        return err("Email hoặc mật khẩu không đúng", 401)
    security.clear_failures(account_key)
    if user["status"] == "locked":
        return err("Tài khoản của bạn đã bị khóa. Vui lòng liên hệ Admin.", 403)
    # Bật xác thực 2 lớp: chưa đăng nhập ngay, chờ mã 6 số ở /api/auth/login/2fa (phiên mới, chống chiếm phiên)
    if user["totp_enabled"]:
        sess = session.get(request)
        await sess.regenerate()
        sess["pending2fa"] = {"userId": user["id"], "expires": int(time.time() * 1000) + TOTP_PENDING_MS, "attempts": 0}
        return ok({"requires_2fa": True})
    return await complete_login(request, user)


@router.post("/api/auth/login/2fa")
async def login_2fa(request: Request):
    sess = session.get(request)
    pending = sess.get("pending2fa")
    if not pending or pending["expires"] < time.time() * 1000:
        sess.pop("pending2fa", None)
        return err("Phiên đăng nhập đã hết hạn, vui lòng đăng nhập lại", 401)
    if pending["attempts"] >= TOTP_MAX_ATTEMPTS:
        sess.pop("pending2fa", None)
        return err("Bạn đã nhập sai quá nhiều lần, vui lòng đăng nhập lại", 429)
    code = str((await body(request)).get("code") or "").strip()
    totp_key = f"totp:{pending['userId']}"
    wait = security.locked_minutes([(totp_key, TOTP_MAX_PER_ACCOUNT)])
    if wait:
        sess.pop("pending2fa", None)
        return err(f"Nhập sai mã xác thực quá nhiều lần. Vui lòng thử lại sau {wait} phút.", 429)
    user = await db.query_one(
        "SELECT id,name,email,role,status,totp_enabled,totp_secret,totp_recovery_codes,session_version FROM users WHERE id=?",
        [pending["userId"]])
    if not user or not user["totp_enabled"] or user["status"] == "locked":
        sess.pop("pending2fa", None)
        return err("Không thể đăng nhập, vui lòng thử lại", 401)
    valid = security.verify_totp(user["totp_secret"], code)
    recovery_left = None
    if not valid and code:
        # Mã dự phòng: đúng thì xóa khỏi danh sách để không dùng lại được
        hashes = security.parse_json_array(user["totp_recovery_codes"])
        h = security.hash_recovery_code(code)
        if h in hashes:
            hashes.remove(h)
            # So khớp giá trị cũ để hai yêu cầu đồng thời không dùng chung một mã
            result = await db.query("UPDATE users SET totp_recovery_codes=? WHERE id=? AND totp_recovery_codes=?",
                                    [json.dumps(hashes, separators=(",", ":")), user["id"], user["totp_recovery_codes"]])
            valid = result.affected_rows == 1
            recovery_left = len(hashes)
    if not valid:
        security.record_failure(totp_key)
        pending["attempts"] += 1
        return err(f"Mã xác thực không đúng (còn {TOTP_MAX_ATTEMPTS - pending['attempts']} lần thử)", 401)
    sess.pop("pending2fa", None)
    return await complete_login(request, user, None if recovery_left is None else {"recovery_codes_left": recovery_left})


@router.post("/api/auth/logout")
async def logout(request: Request):
    await session.get(request).destroy()
    return ok()


# ── Quên mật khẩu & xác nhận email ────────────────────────────
async def find_resettable_user(email) -> dict | None:
    """Tài khoản được phép đặt lại mật khẩu: đang hoạt động (GV chờ duyệt bị khóa thì chưa cần)."""
    if not isinstance(email, str) or not email.strip():
        return None
    return await db.query_one(
        "SELECT id, name, email FROM users WHERE email=? AND status='active' AND deleted_at IS NULL LIMIT 1",
        [email.strip().lower()])


@router.get("/api/auth/mail-status")
async def mail_status():
    return ok({"configured": mailer.is_configured()})


@router.post("/api/auth/password/forgot")
async def password_forgot(request: Request):
    """Luôn trả cùng một câu trả lời để không lộ email nào đã đăng ký."""
    email = str((await body(request)).get("email") or "").strip().lower()
    if not re.search(r"\S+@\S+\.\S+", email):
        return err("Email không hợp lệ")
    if security.rate_limited("forgot:" + client_ip(request), 10, 15 * 60 * 1000):
        return err("Bạn yêu cầu quá nhiều lần, vui lòng thử lại sau ít phút", 429)
    reply = ok({"message": "Nếu email đã đăng ký, mã đặt lại mật khẩu đã được gửi. Hãy kiểm tra hộp thư, kể cả mục Spam.",
                "cooldown": email_codes.EMAIL_CODE_COOLDOWN_S, "minutes": email_codes.EMAIL_CODE_MINUTES})
    try:
        user = await find_resettable_user(email)
        if not user:
            return reply
        issued = await email_codes.issue(user["id"], "reset_password")
        if issued.get("code"):
            await mailer.send_reset_code(user["email"], user["name"], issued["code"], email_codes.EMAIL_CODE_MINUTES)
        return reply
    except Exception as e:  # noqa: BLE001
        print(e, flush=True)
        return err("Không gửi được email lúc này, vui lòng thử lại sau", 503)


@router.post("/api/auth/password/verify")
async def password_verify(request: Request):
    b = await body(request)
    user = await find_resettable_user(b.get("email"))
    if not user:
        return err("Mã không đúng hoặc đã hết hạn. Hãy yêu cầu mã mới")
    problem = await email_codes.check(user["id"], "reset_password", b.get("code"), False)
    return err(problem) if problem else ok()


@router.post("/api/auth/password/reset")
async def password_reset(request: Request):
    b = await body(request)
    problem = security.password_error(b.get("new_password"))
    if problem:
        return err(problem)
    user = await find_resettable_user(b.get("email"))
    if not user:
        return err("Mã không đúng hoặc đã hết hạn. Hãy yêu cầu mã mới")
    problem = await email_codes.check(user["id"], "reset_password", b.get("code"), True)
    if problem:
        return err(problem)
    hashed = await security.hash_password(b["new_password"])
    # Đặt lại được bằng mã gửi tới hộp thư nghĩa là email này đúng của người dùng
    await db.query(
        "UPDATE users SET password=?, email_verified_at=COALESCE(email_verified_at, NOW()), session_version=session_version+1 WHERE id=?",
        [hashed, user["id"]])
    mailer.send_later(mailer.send_password_changed(user["email"], user["name"]), "Không gửi được email báo đổi mật khẩu")
    return ok()


@router.post("/api/user/email/send-code")
async def email_send_code(request: Request):
    me = security.auth_required(request)
    try:
        user = await db.query_one("SELECT id, name, email, email_verified_at FROM users WHERE id=?", [me["id"]])
        if user["email_verified_at"]:
            return err("Email của bạn đã được xác nhận")
        issued = await email_codes.send_verify_email_code(user)
        if issued.get("wait_seconds"):
            w = issued["wait_seconds"]
            return err(f"Vui lòng chờ {w} giây rồi gửi lại", 429, {"wait_seconds": w})
        return ok({"cooldown": email_codes.EMAIL_CODE_COOLDOWN_S, "minutes": email_codes.EMAIL_CODE_MINUTES})
    except Exception as e:  # noqa: BLE001
        print(e, flush=True)
        return err("Không gửi được email lúc này, vui lòng thử lại sau", 503)


@router.post("/api/user/email/verify")
async def email_verify(request: Request):
    me = security.auth_required(request)
    problem = await email_codes.check(me["id"], "verify_email", (await body(request)).get("code"), True)
    if problem:
        return err(problem)
    await db.query("UPDATE users SET email_verified_at=NOW() WHERE id=? AND email_verified_at IS NULL", [me["id"]])
    return ok()


# ── Tài khoản hiện tại & đăng ký ──────────────────────────────
@router.get("/api/auth/me")
async def me(request: Request):
    user = security.auth_required(request)
    u = await db.query_one(
        "SELECT id,name,email,role,phone,specialty,avatar,status,sound_effects,totp_enabled,ai_language,ui_language,created_at "
        "FROM users WHERE id=? LIMIT 1", [user["id"]])
    return ok(u)


CV_DIR = config.ROOT / "uploads" / "cv"
CV_MAX_BYTES = 10 * 1024 * 1024
CV_EXTS = {".pdf", ".doc", ".docx"}


def safe_ext(name: str) -> str:
    ext = re.sub(r"[^a-z0-9.]", "", os.path.splitext(str(name or ""))[1].lower())
    return ext if re.fullmatch(r"\.[a-z0-9]{1,10}", ext) else ""


async def save_cv(file: UploadFile) -> tuple[str | None, str | None]:
    """Lưu CV vào uploads/cv. Trả (đường dẫn tương đối, lỗi)."""
    if os.path.splitext(file.filename or "")[1].lower() not in CV_EXTS:
        return None, "Chỉ chấp nhận file PDF hoặc Word (.doc, .docx)"
    data = await file.read(CV_MAX_BYTES + 1)
    if len(data) > CV_MAX_BYTES:
        return None, "File CV tối đa 10 MB"
    CV_DIR.mkdir(parents=True, exist_ok=True)
    rand = "".join(random.choices(string.ascii_lowercase + string.digits, k=11))
    filename = f"cv_{int(time.time() * 1000)}_{rand}{safe_ext(file.filename)}"
    (CV_DIR / filename).write_bytes(data)
    return "uploads/cv/" + filename, None


@router.post("/api/auth/register")
async def register(request: Request):
    b = await body(request)
    form = await request.form() if "multipart/form-data" in request.headers.get("content-type", "") else {}
    cv = form.get("cv") if form else None
    cv = cv if cv is not None and not isinstance(cv, str) and getattr(cv, "filename", "") else None
    name, email, password, role = b.get("name"), b.get("email"), b.get("password"), b.get("role")

    if security.rate_limited("register:" + client_ip(request), 15, 60 * 60 * 1000):
        return err("Bạn tạo quá nhiều tài khoản, vui lòng thử lại sau", 429)
    if security.person_name_error(name):
        return err(security.person_name_error(name))
    if not isinstance(email, str) or not re.search(r"\S+@\S+\.\S+", email):
        return err("Email không hợp lệ")
    if security.password_error(password):
        return err(security.password_error(password))
    if role not in ("user", "gv"):
        return err("Vai trò không hợp lệ")
    if role == "gv" and not cv:
        return err("Giảng viên cần nộp CV để đăng ký")
    if await db.query_one("SELECT id FROM users WHERE email=? LIMIT 1", [email.lower()]):
        return err("Email này đã được đăng ký. Vui lòng đăng nhập hoặc dùng email khác.")

    cv_url = None
    if cv:
        cv_url, problem = await save_cv(cv)
        if problem:
            return err(problem)
    try:
        hashed = await security.hash_password(password)
        status = "locked" if role == "gv" else "active"
        await db.query("INSERT INTO users (name,email,password,role,status,cv_url) VALUES (?,?,?,?,?,?) RETURNING id",
                       [name.strip(), email.lower(), hashed, role, status, cv_url])
    except Exception:
        if cv_url:
            (config.ROOT / cv_url).unlink(missing_ok=True)
        raise
    # Không tự gửi mã lúc đăng ký: mã qua email chỉ dùng khi quên mật khẩu hoặc học viên tự bấm gửi trong Cài đặt
    return ok({"name": name.strip(), "email": email.lower(), "role": role, "status": status}, 201)
