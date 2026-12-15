"""Gọi mô hình AI (Google Gemini, Interactions API), chuyển từ ai.js.

Cấu hình: GEMINI_API_KEY, GEMINI_API_KEYS (xoay vòng), GEMINI_MODEL, GEMINI_MODEL_FALLBACKS,
AI_MAX_CONCURRENT, AI_QUEUE_MAX, AI_PROVIDER=mock (chạy thử/kiểm thử: trả dữ liệu mẫu, không gọi Google).

Hết lượt (429) ở một cặp key+model thì chuyển cặp khác; model quá tải (5xx) thì bỏ model đó;
mọi cặp đều bận thì chờ đúng số giây Google báo (tối đa 25 giây) rồi thử lại model chính một lần.
Mọi tính năng đều yêu cầu JSON theo schema; server kiểm tra lại từng trường trước khi dùng.
"""
from __future__ import annotations

import asyncio
import copy
import json
import math
import os
import re
import sys
from collections import deque

MODEL = os.environ.get("GEMINI_MODEL") or "gemini-3.6-flash"
MOCK = os.environ.get("AI_PROVIDER") == "mock"
REQUEST_TIMEOUT_S = 90
THINKING_LEVELS = ["low", "medium", "high"]
MAX_WAIT_MS = 25 * 1000
SERVER_RETRY_MS = 2000


def _split(value) -> list[str]:
    return [s.strip() for s in str(value or "").split(",") if s.strip()]


def models() -> list[str]:
    """Model chính rồi các model dự phòng (chỉ dòng 3.x: dòng 2.5 bỏ qua schema JSON)."""
    return list(dict.fromkeys([MODEL, *_split(os.environ.get("GEMINI_MODEL_FALLBACKS") or "gemini-3.1-flash-lite,gemini-3.5-flash")]))


def api_keys() -> list[str]:
    keys = _split(os.environ.get("GEMINI_API_KEYS"))
    if os.environ.get("GEMINI_API_KEY"):
        keys.insert(0, os.environ["GEMINI_API_KEY"].strip())
    return list(dict.fromkeys(keys))


def _int_env(name, default):
    try:
        v = float(os.environ.get(name) or "nan")
    except ValueError:
        v = math.nan
    return int(v) if v == v and v else default


MAX_CONCURRENT = max(1, _int_env("AI_MAX_CONCURRENT", 4))
QUEUE_MAX = max(0, _int_env("AI_QUEUE_MAX", 20))
_running = 0
_waiting: deque[asyncio.Future] = deque()
_clients: dict = {}
_sleep = asyncio.sleep  # kiểm thử thay bằng hàm chờ giả
_key_index = 0


class AiError(Exception):
    """code: not_configured | invalid_key | quota | blocked | incomplete | bad_output | unavailable | busy"""

    def __init__(self, code: str, message: str, status: int = 502, usage: dict | None = None):
        super().__init__(message)
        self.code, self.message, self.status, self.usage = code, message, status, usage


async def _acquire() -> None:
    global _running
    if _running < MAX_CONCURRENT:
        _running += 1
        return
    if len(_waiting) >= QUEUE_MAX:
        raise AiError("busy", "Trợ lý AI đang phục vụ nhiều người cùng lúc, bạn thử lại sau khoảng một phút nhé.", 429)
    fut = asyncio.get_running_loop().create_future()
    _waiting.append(fut)
    await fut


def _release() -> None:
    global _running
    while _waiting:
        fut = _waiting.popleft()
        if not fut.done():
            fut.set_result(None)  # nhường chỗ cho người đang xếp hàng
            return
    _running = max(0, _running - 1)


def queue_status() -> dict:
    return {"running": _running, "waiting": len(_waiting), "max_concurrent": MAX_CONCURRENT}


def is_configured() -> bool:
    return MOCK or bool(api_keys())


def model_name() -> str:
    return "mock" if MOCK else MODEL


def _client(key: str):
    if key not in _clients:
        from google.genai import Client
        _clients[key] = Client(api_key=key)
    return _clients[key]


def _status(e) -> int | None:
    """Mã HTTP của lỗi: status_code (thư viện google-genai) hoặc status (lỗi giả lập trong kiểm thử)."""
    for attr in ("status_code", "status"):
        v = getattr(e, attr, None)
        if isinstance(v, int):
            return v
    return None


def _is_server_busy(e) -> bool:
    s = _status(e)
    return isinstance(s, int) and 500 <= s <= 504


def _body_text(e) -> str:
    body = getattr(e, "body", None)
    return (json.dumps(body, ensure_ascii=False) if body is not None and not isinstance(body, str) else str(body or "")) or str(e)


def retry_after_ms(e) -> int:
    """Google báo chờ bao lâu (RetryInfo của lỗi 429)."""
    m = re.search(r"retry[^0-9]{0,40}?(\d+(?:\.\d+)?)s", _body_text(e) + " " + str(e), re.I)
    return math.ceil(float(m.group(1)) * 1000) + 500 if m else 0


def translate_error(e, wait_seconds: int = 0) -> AiError:
    """Đổi lỗi Gemini thành thông báo tiếng Việt (chi tiết kỹ thuật chỉ in ra log máy chủ)."""
    body = _body_text(e)
    status = _status(e)
    print("[AI] lỗi Gemini:", type(e).__name__, "| status:", status, "|", str(e)[:300], "|", body[:300], file=sys.stderr, flush=True)
    if status == 400 and re.search(r"API_KEY_INVALID|API key not valid", body, re.I):
        return AiError("invalid_key", "Khóa Gemini API không hợp lệ. Quản trị viên cần kiểm tra GEMINI_API_KEY.", 503)
    if status in (401, 403):
        return AiError("invalid_key", "Khóa Gemini API không có quyền dùng mô hình này.", 503)
    if status == 429:
        return AiError("quota", f"Trợ lý AI đang bận vì gói miễn phí giới hạn số lượt mỗi phút. Bạn thử lại sau khoảng {wait_seconds} giây nhé."
                       if wait_seconds else "Trợ lý AI đang quá tải hoặc đã hết lượt miễn phí trong ngày. Vui lòng thử lại sau ít phút.", 429)
    if status == 404:
        return AiError("unavailable", f"Không tìm thấy mô hình {MODEL}. Quản trị viên cần kiểm tra GEMINI_MODEL.", 503)
    if "Timeout" in type(e).__name__ or re.search(r"timeout|timed out", str(e), re.I):
        return AiError("unavailable", "Trợ lý AI phản hồi quá lâu, vui lòng thử lại.", 504)
    if _is_server_busy(e):
        return AiError("unavailable", "Máy chủ AI của Google đang quá tải, bạn thử lại sau ít phút nhé.", 503)
    return AiError("unavailable", "Chưa kết nối được tới trợ lý AI, vui lòng thử lại sau.", 502)


def read_interaction(interaction, model: str) -> dict:
    usage_obj = getattr(interaction, "usage", None)
    usage = {"input_tokens": getattr(usage_obj, "total_input_tokens", None),
             "output_tokens": getattr(usage_obj, "total_output_tokens", None)}
    status = getattr(interaction, "status", None)
    if status in ("incomplete", "budget_exceeded"):
        raise AiError("incomplete", "Câu trả lời của AI bị cắt ngang, vui lòng thử lại.", 502, usage)
    if status and status != "completed":
        raise AiError("blocked", "Trợ lý AI không trả lời được yêu cầu này.", 502, usage)
    text = str(getattr(interaction, "output_text", None) or "").strip()
    text = re.sub(r"```$", "", re.sub(r"^```(?:json)?\s*", "", text, flags=re.I)).strip()
    try:
        return {"data": json.loads(text), "usage": usage, "model": model}
    except ValueError:
        raise AiError("bad_output", "Trợ lý AI trả về dữ liệu không đúng định dạng, vui lòng thử lại.", 502, usage) from None


async def generate_json(*, system: str, prompt: str, schema: dict, thinking: str = "low", max_output_tokens: int = 8192,
                        tools: list | None = None, mock=None) -> dict:
    """Gọi mô hình, nhận object JSON theo schema. Trả {data, usage: {input_tokens, output_tokens}, model}."""
    if MOCK:
        data = mock({"system": system, "prompt": prompt}) if callable(mock) else mock
        if not data:
            raise AiError("bad_output", "Chưa có dữ liệu mẫu cho tính năng này", 500)
        return {"data": copy.deepcopy(data), "usage": {"input_tokens": 0, "output_tokens": 0}, "model": "mock"}
    keys = api_keys()
    if not keys:
        raise AiError("not_configured", "Trung tâm chưa bật trợ lý AI (chưa cấu hình GEMINI_API_KEY).", 503)
    await _acquire()
    try:
        return await _call_gemini(system, prompt, schema, thinking, max_output_tokens, tools, keys)
    finally:
        _release()


async def _create(key: str, model: str, request: dict):
    return await _client(key).aio.interactions.create(model=model, **request, timeout=REQUEST_TIMEOUT_S)


async def _call_gemini(system, prompt, schema, thinking, max_output_tokens, tools, keys):
    global _key_index
    request = {
        "system_instruction": system,
        "input": prompt,
        "response_format": {"type": "text", "mime_type": "application/json", "schema": schema},
        "generation_config": {"thinking_level": thinking if thinking in THINKING_LEVELS else "low", "max_output_tokens": max_output_tokens},
        **({"tools": tools} if tools else {}),
        "store": False,
    }
    start = _key_index % len(keys)
    _key_index += 1
    attempts = [(keys[(start + i) % len(keys)], m) for i in range(len(keys)) for m in models()]
    wait_ms, server_busy, busy_models = 0, False, set()
    last_error = last_ai_error = None
    for key, model in attempts:
        if model in busy_models:
            continue
        try:
            interaction = await _create(key, model, request)
            if model != MODEL:
                print(f"[AI] {MODEL} đang quá tải, đã trả lời bằng {model}", file=sys.stderr, flush=True)
            return read_interaction(interaction, model)
        except AiError as e:
            if e.code not in ("bad_output", "incomplete"):
                raise
            print(f"[AI] {model} trả lời không đúng định dạng, thử model khác", file=sys.stderr, flush=True)
            last_ai_error = e
        except Exception as e:  # noqa: BLE001
            if _is_server_busy(e):
                print(f"[AI] {model} đang quá tải phía Google (lỗi {_status(e)}), thử model khác", file=sys.stderr, flush=True)
                busy_models.add(model)
                server_busy, last_error = True, e
                continue
            if _status(e) != 429:
                raise translate_error(e) from None
            wait_ms = max(wait_ms, retry_after_ms(e))
            last_error = e
    if (wait_ms or server_busy) and wait_ms <= MAX_WAIT_MS:
        delay = max(wait_ms, SERVER_RETRY_MS if server_busy else 0)
        print(f"[AI] mọi model đều quá tải, chờ {round(delay / 1000)}s rồi thử lại", file=sys.stderr, flush=True)
        await _sleep(delay / 1000)
        try:
            return read_interaction(await _create(keys[start], MODEL, request), MODEL)
        except AiError:
            raise
        except Exception as e:  # noqa: BLE001
            last_error = e
            if _status(e) != 429:
                raise translate_error(e) from None
    if last_ai_error and not last_error:
        raise last_ai_error
    raise translate_error(last_error, math.ceil(wait_ms / 1000) if wait_ms else 0)
