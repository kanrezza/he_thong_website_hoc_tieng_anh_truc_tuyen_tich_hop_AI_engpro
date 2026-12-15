"""Thanh toán VNPay: tạo đơn, Return URL, IPN, trang kết quả (server.js dòng 3651–3775)."""
from __future__ import annotations

import re
import secrets
import sys

from fastapi import APIRouter, Request
from fastapi.responses import RedirectResponse

from .. import db, security, vnpay
from .. import jsutil as js
from ..files import now_ms
from ..http import NodeJSONResponse, body, client_ip, err, ok, site_origin
from ..notify import notify

router = APIRouter()


def vn_money(amount) -> str:
    """Number(x).toLocaleString('vi-VN') cho số tiền nguyên."""
    n = float(amount)
    if n.is_integer():
        return f"{int(n):,}".replace(",", ".")
    whole, frac = f"{n:,.3f}".rstrip("0").split(".")
    return whole.replace(",", ".") + "," + frac


@router.get("/api/payments/config")
async def config():
    return ok({"vnpay": vnpay.is_configured()})


@router.post("/api/payments/vnpay/create")
async def create(request: Request):
    """Body: { course_id }."""
    user = security.role_required(request, "user")
    if not vnpay.is_configured():
        return err("Trung tâm chưa bật thanh toán VNPay, vui lòng chuyển khoản theo hướng dẫn", 503)
    course_id = (await body(request)).get("course_id")
    if not re.fullmatch(r"\d+", js.string(course_id)):
        return err("Khóa học không hợp lệ")
    if security.rate_limited(f"vnpay:{user['id']}", 20, 60 * 60 * 1000):
        return err("Bạn tạo quá nhiều giao dịch, vui lòng thử lại sau", 429)
    course = await db.query_one("SELECT id, title, price FROM courses WHERE id=? AND status='active'", [course_id])
    if not course:
        return err("Khóa học không tồn tại hoặc chưa mở", 404)
    if not (float(course["price"] or 0) > 0):
        return err("Khóa học miễn phí không cần thanh toán")
    enrollment = await db.query_one("SELECT id, status FROM enrollments WHERE user_id=? AND course_id=?", [user["id"], course["id"]])
    if enrollment and enrollment["status"] in ("active", "completed"):
        return err("Bạn đã được kích hoạt khóa học này", 409)
    if not enrollment:
        created = await db.query(
            "INSERT INTO enrollments (user_id, course_id, progress_percent, status, price) VALUES (?,?,0,'pending',?) RETURNING id",
            [user["id"], course["id"], course["price"]])
        enrollment = {"id": created.insert_id, "status": "pending"}
    else:
        await db.query("UPDATE enrollments SET status='pending', price=? WHERE id=? AND status IN ('pending','rejected')",
                       [course["price"], enrollment["id"]])
    txn_ref = f"{now_ms()}{100 + secrets.randbelow(900)}"
    await db.query("INSERT INTO payments (user_id, course_id, enrollment_id, txn_ref, amount) VALUES (?,?,?,?,?)",
                   [user["id"], course["id"], enrollment["id"], txn_ref, course["price"]])
    url = vnpay.build_payment_url(txn_ref=txn_ref, amount=course["price"],
                                  order_info=f"Thanh toan khoa hoc {course['id']} ma don {txn_ref}",
                                  return_url=f"{site_origin(request)}/api/payments/vnpay/return", ip_addr=client_ip(request))
    return ok({"payment_url": url, "txn_ref": txn_ref}, 201)


async def apply_vnpay_result(params: dict) -> dict:
    """Ghi nhận kết quả đã kiểm tra chữ ký. Mã IPN: 00 thành công | 01 không có đơn | 02 đã xác nhận | 04 sai số tiền."""
    payment = await db.query_one(
        "SELECT p.*, c.title AS course_title FROM payments p JOIN courses c ON c.id=p.course_id WHERE p.txn_ref=?",
        [str(params.get("vnp_TxnRef") or "")])
    if not payment:
        return {"code": "01"}
    if js.number(params.get("vnp_Amount")) != float(payment["amount"]) * 100:
        return {"code": "04", "payment": payment}
    if payment["status"] != "pending":
        return {"code": "02", "payment": payment}
    success = params.get("vnp_ResponseCode") == "00" and params.get("vnp_TransactionStatus") == "00"
    status = "paid" if success else "failed"
    updated = await db.query(
        """UPDATE payments SET status=?, response_code=?, transaction_no=?, bank_code=?, pay_date=?,
             paid_at = CASE WHEN ?::text = 'paid' THEN NOW() ELSE NULL END
           WHERE id=? AND status='pending'""",
        [status, params.get("vnp_ResponseCode") or None, params.get("vnp_TransactionNo") or None,
         params.get("vnp_BankCode") or None, params.get("vnp_PayDate") or None, status, payment["id"]])
    if not updated.affected_rows:
        return {"code": "02", "payment": payment}
    if success and payment["enrollment_id"]:
        activated = await db.query(
            """UPDATE enrollments SET status='active', activated_at=COALESCE(activated_at, NOW())
               WHERE id=? AND status IN ('pending','rejected')""", [payment["enrollment_id"]])
        if activated.affected_rows:
            await notify(payment["user_id"], type="enroll_active",
                         title=f"Thanh toán thành công, chào mừng bạn đến với khóa {payment['course_title']}!",
                         body=f"VNPay đã xác nhận học phí {vn_money(payment['amount'])}đ. Khóa học đã được kích hoạt, bắt đầu bài học đầu tiên ngay nhé.",
                         link=f"course-learn.html?id={payment['course_id']}", dedupe_key=f"enroll_active:{payment['enrollment_id']}")
    return {"code": "00", "payment": payment, "success": success}


@router.get("/api/payments/vnpay/return")
async def vnpay_return(request: Request):
    """VNPay chuyển trình duyệt của học viên về đây."""
    query = dict(request.query_params)
    ref = vnpay.encode_uri_component(str(query.get("vnp_TxnRef") or ""))
    if not vnpay.verify(query):
        return RedirectResponse(f"/pages/payment-result.html?ref={ref}&error=signature", 302)
    try:
        await apply_vnpay_result(query)
    except Exception as e:  # noqa: BLE001
        print(e, file=sys.stderr, flush=True)
        return RedirectResponse(f"/pages/payment-result.html?ref={ref}&error=server", 302)
    return RedirectResponse(f"/pages/payment-result.html?ref={ref}", 302)


@router.get("/api/payments/vnpay/ipn")
async def vnpay_ipn(request: Request):
    """VNPay gọi thẳng từ máy chủ của họ."""
    query = dict(request.query_params)
    if not vnpay.verify(query):
        return NodeJSONResponse({"RspCode": "97", "Message": "Invalid signature"})
    try:
        code = (await apply_vnpay_result(query))["code"]
    except Exception as e:  # noqa: BLE001
        print(e, file=sys.stderr, flush=True)
        return NodeJSONResponse({"RspCode": "99", "Message": "Unknown error"})
    messages = {"00": "Confirm Success", "01": "Order not found", "02": "Order already confirmed", "04": "Invalid amount"}
    return NodeJSONResponse({"RspCode": code, "Message": messages[code]})


async def find_payment(txn_ref: str, user_id: int) -> dict | None:
    """Một giao dịch của đúng người dùng này, kèm lời giải thích mã trả về của VNPay."""
    payment = await db.query_one(
        """SELECT p.txn_ref, p.amount, p.status, p.response_code, p.transaction_no, p.bank_code, p.created_at, p.paid_at,
                  c.id AS course_id, c.title AS course_title
           FROM payments p JOIN courses c ON c.id=p.course_id WHERE p.txn_ref=? AND p.user_id=?""", [txn_ref, user_id])
    return {**payment, "message": vnpay.RESPONSE_MESSAGES.get(payment["response_code"])} if payment else None


@router.get("/api/user/payments/{txn_ref}")
async def payment_detail(request: Request, txn_ref: str):
    user = security.auth_required(request)
    payment = await find_payment(txn_ref, user["id"])
    if not payment:
        return err("Không tìm thấy giao dịch", 404)
    return ok(payment)
