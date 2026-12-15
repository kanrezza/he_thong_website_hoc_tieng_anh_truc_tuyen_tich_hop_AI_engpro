"""Phản hồi JSON và đọc dữ liệu yêu cầu, giữ đúng định dạng của bản Node.

- ok(data, status) → {"success": true, "data": ...}
- err(message, status) → {"success": false, "message": ...}
- Ngày giờ in ra giống JSON.stringify(Date) của Node: giờ UTC, 3 số mili giây, hậu tố Z.
  Cột TIMESTAMP và DATE (không múi giờ) được hiểu theo giờ địa phương của máy chủ, như thư viện pg của Node.
"""
from __future__ import annotations

import json
from datetime import date, datetime, timezone
from datetime import time as dt_time
from decimal import Decimal
from typing import Any

from fastapi import Request
from fastapi.responses import JSONResponse

from . import config


def _to_utc_iso(dt: datetime) -> str:
    if dt.tzinfo is None:
        dt = dt.astimezone()  # giờ địa phương của máy chủ
    dt = dt.astimezone(timezone.utc)
    return dt.strftime("%Y-%m-%dT%H:%M:%S.") + f"{dt.microsecond // 1000:03d}Z"


def _default(value: Any):
    if isinstance(value, datetime):
        return _to_utc_iso(value)
    if isinstance(value, date):
        return _to_utc_iso(datetime(value.year, value.month, value.day))
    if isinstance(value, dt_time):
        return value.isoformat()  # cột TIME: pg của Node trả chuỗi "21:00:00"
    if isinstance(value, Decimal):
        return float(value)
    if isinstance(value, (set, tuple)):
        return list(value)
    if isinstance(value, (bytes, bytearray)):
        return value.decode("utf-8", "replace")
    raise TypeError(f"Không chuyển được sang JSON: {type(value).__name__}")


def _js_numbers(value: Any) -> Any:
    """Số như JSON.stringify của Node: 4.0 → 4, NaN/Infinity → null; Decimal → số."""
    if isinstance(value, float):
        if value != value or value in (float("inf"), float("-inf")):
            return None
        return int(value) if value.is_integer() and abs(value) < 2**53 else value
    if isinstance(value, Decimal):
        return _js_numbers(float(value))
    if isinstance(value, dict):
        return {k: _js_numbers(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [_js_numbers(v) for v in value]
    return value


def dumps(value: Any) -> str:
    return json.dumps(_js_numbers(value), default=_default, ensure_ascii=False, separators=(",", ":"))


class NodeJSONResponse(JSONResponse):
    def render(self, content: Any) -> bytes:
        return dumps(content).encode("utf-8")


def ok(data: Any = None, status: int = 200) -> NodeJSONResponse:
    return NodeJSONResponse({"success": True, "data": data}, status_code=status)


def err(message: str, status: int = 400, data: Any = None) -> NodeJSONResponse:
    body = {"success": False, "message": message}
    if data is not None:
        body["data"] = data
    return NodeJSONResponse(body, status_code=status)


class HTTPError(Exception):
    """Ném ra trong route để trả err() ngay, thay cho kiểu `if (!user) return;` của Node."""

    def __init__(self, message: str, status: int = 400, data: Any = None):
        self.message, self.status, self.data = message, status, data


async def body(request: Request) -> dict:
    """req.body của Express: JSON, form-urlencoded hoặc multipart (chỉ phần chữ). Không có thì {}."""
    cached = getattr(request.state, "_body", None)
    if cached is not None:
        return cached
    ctype = request.headers.get("content-type", "")
    data: Any = {}
    try:
        if "application/json" in ctype:
            raw = await request.body()
            data = json.loads(raw) if raw else {}
        elif "application/x-www-form-urlencoded" in ctype or "multipart/form-data" in ctype:
            form = await request.form()
            data = {k: v for k, v in form.items() if isinstance(v, str)}
    except (ValueError, UnicodeDecodeError):
        raise HTTPError("Dữ liệu gửi lên không hợp lệ", 400)
    if not isinstance(data, dict):
        data = {}
    request.state._body = data
    return data


def client_ip(request: Request) -> str:
    """req.ip của Express: chỉ tin X-Forwarded-For khi bật TRUST_PROXY."""
    if config.TRUST_PROXY:
        fwd = request.headers.get("x-forwarded-for")
        if fwd:
            return fwd.split(",")[0].strip()
    return request.client.host if request.client else ""


def site_origin(request: Request) -> str:
    return config.APP_URL or f"{request.url.scheme}://{request.headers.get('host', '')}"
