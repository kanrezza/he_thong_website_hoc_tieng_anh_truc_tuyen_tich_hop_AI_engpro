"""Thanh toán học phí qua VNPay (API 2.1.0), chuyển từ vnpay.js.

Cấu hình: VNP_TMN_CODE, VNP_HASH_SECRET, VNP_URL (mặc định môi trường thử nghiệm).
"""
from __future__ import annotations

import hashlib
import hmac as _hmac
import os
import re
import unicodedata
from datetime import datetime, timedelta, timezone
from urllib.parse import quote

TMN_CODE = os.environ.get("VNP_TMN_CODE", "")
HASH_SECRET = os.environ.get("VNP_HASH_SECRET", "")
PAY_URL = os.environ.get("VNP_URL") or "https://sandbox.vnpayment.vn/paymentv2/vpcpay.html"


def is_configured() -> bool:
    return bool(TMN_CODE and HASH_SECRET)


def encode_uri_component(s: str) -> str:
    return quote(s, safe="-_.!~*'()")


def vnp_date(dt: datetime) -> str:
    """Giờ GMT+7, dạng yyyyMMddHHmmss."""
    return dt.astimezone(timezone(timedelta(hours=7))).strftime("%Y%m%d%H%M%S")


def _js_str(v) -> str:
    if isinstance(v, bool):
        return "true" if v else "false"
    if isinstance(v, float) and v.is_integer():
        return str(int(v))
    return str(v)


def sign_data(params: dict) -> str:
    """Tham số xếp theo tên, mã hóa URL (dấu cách thành +), nối bằng &; giữ cả tham số rỗng."""
    keys = sorted(k for k, v in params.items() if k not in ("vnp_SecureHash", "vnp_SecureHashType") and v is not None)
    return "&".join(f"{encode_uri_component(k)}={encode_uri_component(_js_str(params[k])).replace('%20', '+')}" for k in keys)


def hmac(data: str, secret: str | None = None) -> str:
    return _hmac.new((HASH_SECRET if secret is None else secret).encode(), data.encode("utf-8"), hashlib.sha512).hexdigest()


def ascii_text(text) -> str:
    """Tên đơn hàng VNPay chỉ nhận chữ không dấu."""
    s = unicodedata.normalize("NFD", str(text))
    s = re.sub(r"[̀-ͯ]", "", s).replace("đ", "d").replace("Đ", "D")
    s = re.sub(r"[^A-Za-z0-9 .,:_-]", " ", s)
    return re.sub(r"\s+", " ", s).strip()[:255]


def build_payment_url(*, txn_ref: str, amount, order_info: str, return_url: str, ip_addr: str | None,
                      now: datetime | None = None, expire_minutes: int = 15) -> str:
    from .learning import js_round
    now = now or datetime.now(timezone.utc)
    params = {
        "vnp_Version": "2.1.0", "vnp_Command": "pay", "vnp_TmnCode": TMN_CODE, "vnp_Locale": "vn", "vnp_CurrCode": "VND",
        "vnp_TxnRef": txn_ref, "vnp_OrderInfo": ascii_text(order_info), "vnp_OrderType": "other",
        "vnp_Amount": js_round(float(amount)) * 100,
        "vnp_ReturnUrl": return_url,
        "vnp_IpAddr": ip_addr if ip_addr and ":" not in ip_addr else "127.0.0.1",
        "vnp_CreateDate": vnp_date(now),
        "vnp_ExpireDate": vnp_date(now + timedelta(minutes=expire_minutes)),
    }
    data = sign_data(params)
    return f"{PAY_URL}?{data}&vnp_SecureHash={hmac(data)}"


def verify(query: dict) -> bool:
    """Kiểm tra chữ ký dữ liệu VNPay gửi về (Return URL hoặc IPN)."""
    received = str(query.get("vnp_SecureHash") or "").lower()
    if not HASH_SECRET or not received:
        return False
    return _hmac.compare_digest(received, hmac(sign_data(query)))


RESPONSE_MESSAGES = {
    "00": "Giao dịch thành công",
    "07": "Giao dịch bị nghi ngờ gian lận",
    "09": "Thẻ/tài khoản chưa đăng ký dịch vụ Internet Banking",
    "10": "Xác thực thông tin thẻ/tài khoản không đúng quá 3 lần",
    "11": "Đã hết thời gian chờ thanh toán",
    "12": "Thẻ/tài khoản bị khóa",
    "13": "Nhập sai mật khẩu xác thực giao dịch (OTP)",
    "24": "Bạn đã hủy giao dịch",
    "51": "Tài khoản không đủ số dư",
    "65": "Tài khoản đã vượt quá hạn mức giao dịch trong ngày",
    "75": "Ngân hàng thanh toán đang bảo trì",
    "79": "Nhập sai mật khẩu thanh toán quá số lần quy định",
    "99": "Lỗi không xác định",
}
