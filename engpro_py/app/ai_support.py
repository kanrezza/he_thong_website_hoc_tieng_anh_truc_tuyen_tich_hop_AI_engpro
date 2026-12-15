"""Phần dùng chung của các tính năng trợ lý AI (server.js dòng 5699–5843): giới hạn lượt, ghi lượt dùng,
ngôn ngữ trả lời, kiểm tra kết quả AI. Câu lệnh và schema nằm ở data/ai_prompts.json (xuất từ server.js)."""
from __future__ import annotations

import json
import os
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

from . import ai, db, security
from . import jsutil as js
from .http import HTTPError
from .notify import notify_admins

PROMPTS = json.loads((Path(__file__).parent / "data" / "ai_prompts.json").read_text(encoding="utf-8"))


def compile_patterns(items: list) -> list[re.Pattern]:
    return [re.compile(p["$regex"], re.I if "i" in p.get("flags", "") else 0) for p in items]


FEATURE_LABELS: dict = PROMPTS["AI_FEATURE_LABELS"]
DAILY_LIMITS: dict = dict(PROMPTS["AI_DAILY_LIMITS"])
for _feature in DAILY_LIMITS:
    _v = js.number(os.environ.get(f"AI_LIMIT_{_feature.upper()}"))
    if js.is_integer(_v) and _v > 0:
        DAILY_LIMITS[_feature] = int(_v)
_total = js.number(os.environ.get("AI_DAILY_TOTAL"))
DAILY_TOTAL = int(_total) if js.is_integer(_total) and _total > 0 else 0
TOTAL_WARN_AT = 0.8
LANGUAGES: dict = PROMPTS["AI_LANGUAGES"]
LANGUAGE_FEATURES: list = PROMPTS["AI_LANGUAGE_FEATURES"]


def is_id(value) -> bool:
    s = "" if value is None else js.string(value)
    return bool(re.fullmatch(r"\d+", s)) and int(s) > 0


def ai_text(value, max_len: int = 1500) -> str:
    """Chuẩn hóa chữ AI trả về và cắt ở khoảng trắng gần nhất để không đứt giữa một từ."""
    text = "" if value is None else js.string(value)
    text = re.sub(r"\n{3,}", "\n\n", text.replace("\r", "")).strip()
    if len(text) <= max_len:
        return text
    cut = text[:max_len]
    space = cut.rfind(" ")
    return (cut[:space] if space > max_len * 0.6 else cut).rstrip() + "…"


def ai_list(value, max_items: int, max_len: int = 400) -> list[str]:
    items = value if isinstance(value, list) else []
    return [t for t in (ai_text(i, max_len) for i in items) if t][:max_items]


async def used_today(user_id: int, feature: str) -> int:
    row = await db.query_one(
        """SELECT COUNT(*) AS n FROM ai_usage
           WHERE user_id=? AND feature=? AND status='ok' AND created_at >= date_trunc('day', NOW())
             AND guard IS DISTINCT FROM 'web_check'""", [user_id, feature])
    return int(row["n"])


async def remaining(user: dict, feature: str):
    return None if user["role"] == "admin" else max(0, DAILY_LIMITS[feature] - await used_today(user["id"], feature))


async def language_of(user_id: int) -> str:
    row = await db.query_one("SELECT ai_language FROM users WHERE id=?", [user_id])
    lang = row and row.get("ai_language")
    return lang if lang in LANGUAGES else "en"  # mặc định trợ lý trả lời bằng tiếng Anh


async def with_language(user: dict, feature: str, request: dict) -> dict:
    if feature not in LANGUAGE_FEATURES:
        return request
    lang = await language_of(user["id"])
    return request if lang == "vi" else {**request, "system": request["system"] + LANGUAGES[lang]["directive"]}


async def total_today() -> int:
    row = await db.query_one("SELECT COUNT(*) AS n FROM ai_usage WHERE status='ok' AND created_at >= date_trunc('day', NOW())")
    return int(row["n"])


async def log_usage(user_id: int, feature: str, status: str, *, model=None, usage=None, code=None, guard=None) -> None:
    usage = usage or {}
    try:
        await db.query(
            "INSERT INTO ai_usage (user_id, feature, status, model, input_tokens, output_tokens, error_code, guard) VALUES (?,?,?,?,?,?,?,?)",
            [user_id, feature, status, model, usage.get("input_tokens"), usage.get("output_tokens"), code, guard])
    except Exception as e:  # noqa: BLE001
        print("Không ghi được lượt dùng AI:", e, file=sys.stderr, flush=True)


async def require_available(user: dict, feature: str) -> None:
    """AI đã bật và còn lượt; không thì ném HTTPError như aiAvailable() của Node."""
    if not ai.is_configured():
        raise HTTPError("Trung tâm chưa bật trợ lý AI. Quản trị viên cần thêm GEMINI_API_KEY vào cấu hình.", 503)
    if user["role"] != "admin" and await used_today(user["id"], feature) >= DAILY_LIMITS[feature]:
        raise HTTPError(f"Bạn đã dùng hết {DAILY_LIMITS[feature]} lượt {FEATURE_LABELS[feature]} hôm nay. Quay lại vào ngày mai nhé.", 429)
    if security.rate_limited(f"ai:{user['id']}", 20, 10 * 60 * 1000):
        raise HTTPError("Bạn gửi yêu cầu cho trợ lý AI quá nhanh, vui lòng thử lại sau ít phút.", 429)
    if DAILY_TOTAL and user["role"] == "user":
        total = await total_today()
        if total >= DAILY_TOTAL:
            raise HTTPError("Hôm nay trung tâm đã dùng hết lượt trợ lý AI dành cho cả hệ thống. Bạn quay lại vào ngày mai nhé.", 429)
        if total >= int(DAILY_TOTAL * TOTAL_WARN_AT):
            await notify_admins(
                type="ai_quota_warning", title="Lượt trợ lý AI của hệ thống sắp hết",
                body=f"Hôm nay đã dùng {total}/{DAILY_TOTAL} lượt. Hết trần thì học viên tạm thời không dùng được AI, có thể nới bằng AI_DAILY_TOTAL trong cấu hình.",
                link="dashboard-admin.html#ai", dedupe_key=f"ai_quota_warning:{datetime.now(timezone.utc).date().isoformat()}")


async def run_background(user: dict, feature: str, request: dict, *, guard: str | None = None) -> dict:
    """Gọi AI và ghi lượt dùng; lỗi được ném lại cho nơi gọi."""
    try:
        result = await ai.generate_json(**await with_language(user, feature, request))
    except Exception as e:
        await log_usage(user["id"], feature, "error", model=ai.model_name(), usage=getattr(e, "usage", None),
                        code=getattr(e, "code", None) or "error", guard=guard)
        raise
    await log_usage(user["id"], feature, "ok", model=result["model"], usage=result["usage"], guard=guard)
    return result


async def run(user: dict, feature: str, request: dict, *, guard: str | None = None) -> dict:
    """Như run_background nhưng đổi lỗi thành HTTPError tiếng Việt (runAi của Node)."""
    try:
        return await run_background(user, feature, request, guard=guard)
    except ai.AiError as e:
        raise HTTPError(e.message, e.status) from None
    except Exception as e:  # noqa: BLE001
        print("Lỗi gọi AI:", e, file=sys.stderr, flush=True)
        raise HTTPError("Lỗi hệ thống", 500) from None
