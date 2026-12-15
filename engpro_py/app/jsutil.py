"""Phép ép kiểu kiểu JavaScript để kiểm tra dữ liệu gửi lên giống hệt bản Node (Number(), String(), ||, ...)."""
from __future__ import annotations

import math
import re

NAN = float("nan")
_NUM_RE = re.compile(r"^[+-]?(\d+\.?\d*([eE][+-]?\d+)?|\.\d+([eE][+-]?\d+)?|Infinity)$")


def number(v) -> float:
    """Number(v) của JS."""
    if v is None:
        return 0.0
    if isinstance(v, bool):
        return 1.0 if v else 0.0
    if isinstance(v, (int, float)):
        return float(v)
    if isinstance(v, str):
        s = v.strip()
        if s == "":
            return 0.0
        if re.fullmatch(r"0x[0-9a-f]+", s, re.I):
            return float(int(s, 16))
        if _NUM_RE.match(s):
            return float(s.replace("Infinity", "inf"))
        return NAN
    if isinstance(v, list):
        return number(v[0]) if len(v) == 1 else (0.0 if not v else NAN)
    return NAN


def is_integer(v) -> bool:
    """Number.isInteger(v): chỉ đúng với giá trị kiểu số (không nhận chuỗi, bool)."""
    return isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v) and float(v).is_integer()


def int_number(v) -> int | None:
    """Number(v) nếu là số nguyên, ngược lại None."""
    n = number(v)
    return int(n) if math.isfinite(n) and n.is_integer() else None


def truthy(v) -> bool:
    if isinstance(v, float) and math.isnan(v):
        return False
    return bool(v)


def string(v) -> str:
    """String(v ?? '')."""
    if v is None:
        return ""
    if isinstance(v, bool):
        return "true" if v else "false"
    if isinstance(v, float):
        if math.isnan(v):
            return "NaN"
        return str(int(v)) if v.is_integer() and abs(v) < 1e21 else repr(v)
    if isinstance(v, list):
        return ",".join(string(x) for x in v)
    if isinstance(v, dict):
        return "[object Object]"
    return str(v)


def or_none(v):
    """v || null."""
    return v if truthy(v) else None


def _array_index(key) -> int | None:
    s = str(key)
    if re.fullmatch(r"0|[1-9]\d*", s) and int(s) < 2**32 - 1:
        return int(s)
    return None


def obj(d: dict) -> dict:
    """Thứ tự khóa như object của JS: khóa dạng số nguyên tăng dần trước, các khóa khác giữ thứ tự thêm vào."""
    ints = sorted(((i, k) for k in d if (i := _array_index(k)) is not None), key=lambda x: x[0])
    rest = [k for k in d if _array_index(k) is None]
    return {**{k: d[k] for _, k in ints}, **{k: d[k] for k in rest}}
