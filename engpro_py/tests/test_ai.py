"""Cơ chế đổi model dự phòng, đổi key, chờ thử lại và hàng đợi của app/ai.py (chuyển từ tests/ai-unit.js).
Dùng thư viện Gemini giả và hàm chờ giả nên không gọi mạng, không phải đợi thật."""
from __future__ import annotations

import asyncio
import importlib
import json

import pytest

SCHEMA = {"type": "object", "properties": {"tra_loi": {"type": "string"}}, "required": ["tra_loi"]}
BASE_ENV = {"GEMINI_API_KEY": "key1", "GEMINI_API_KEYS": "", "GEMINI_MODEL": "gemini-3.6-flash",
            "GEMINI_MODEL_FALLBACKS": "gemini-3.1-flash-lite,gemini-3.5-flash", "AI_PROVIDER": ""}


class FakeError(Exception):
    def __init__(self, message: str, status: int):
        super().__init__(message)
        self.status = status


class Interaction:
    def __init__(self, text: str, status: str = "completed"):
        self.status, self.output_text = status, text
        self.usage = type("U", (), {"total_input_tokens": 10, "total_output_tokens": 20})()


class Google:
    """Máy chủ Google giả: ghi lại các lần gọi, model nào hết lượt hoặc quá tải."""

    def __init__(self):
        self.calls: list[tuple[str, str]] = []
        self.quota: list[str] = []
        self.busy: list[str] = []
        self.retry_seconds = 12
        self.slept: list[float] = []
        self.on_sleep = None

    async def create(self, key, model, request):
        self.calls.append((model, key))
        if model in self.busy:
            raise FakeError("This model is currently experiencing high demand. Please try again later.", 503 if "lite" in model else 500)
        if model in self.quota:
            raise FakeError(f"429 You exceeded your current quota. Please retry in {self.retry_seconds}s.", 429)
        return Interaction(json.dumps({"tra_loi": "trả lời từ " + model}, ensure_ascii=False))

    async def sleep(self, seconds):
        self.slept.append(seconds)
        if self.on_sleep:
            self.on_sleep()


def load_ai(monkeypatch, google: Google, **env):
    for k, v in {**BASE_ENV, **env}.items():
        monkeypatch.setenv(k, v)
    import app.ai as mod
    mod = importlib.reload(mod)
    monkeypatch.setattr(mod, "_create", google.create)
    monkeypatch.setattr(mod, "_sleep", google.sleep)
    return mod


def ask(mod):
    return asyncio.run(mod.generate_json(system="x", prompt="y", schema=SCHEMA))


def ask_error(mod):
    with pytest.raises(mod.AiError) as e:
        ask(mod)
    return e.value


@pytest.fixture
def google():
    return Google()


def models(g: Google):
    return [m for m, _ in g.calls]


def test_main_model_answers(monkeypatch, google):
    r = ask(load_ai(monkeypatch, google))
    assert r["model"] == "gemini-3.6-flash" and len(google.calls) == 1


def test_main_model_out_of_quota_falls_back(monkeypatch, google):
    google.quota = ["gemini-3.6-flash"]
    r = ask(load_ai(monkeypatch, google))
    assert r["model"] == "gemini-3.1-flash-lite" and len(google.calls) == 2
    assert r["data"]["tra_loi"] == "trả lời từ gemini-3.1-flash-lite"


def test_two_models_out_of_quota_uses_second_fallback(monkeypatch, google):
    google.quota = ["gemini-3.6-flash", "gemini-3.1-flash-lite"]
    r = ask(load_ai(monkeypatch, google))
    assert r["model"] == "gemini-3.5-flash" and len(google.calls) == 3


def test_all_out_of_quota_waits_then_retries_once(monkeypatch, google):
    google.quota = ["gemini-3.6-flash", "gemini-3.1-flash-lite", "gemini-3.5-flash"]
    e = ask_error(load_ai(monkeypatch, google))
    assert google.slept and google.slept[0] >= 12 and len(google.calls) == 4
    assert e.code == "quota" and "13 giây" in e.message


def test_long_wait_is_not_imposed_on_user(monkeypatch, google):
    google.quota = ["gemini-3.6-flash", "gemini-3.1-flash-lite", "gemini-3.5-flash"]
    google.retry_seconds = 90
    e = ask_error(load_ai(monkeypatch, google))
    assert not google.slept and len(google.calls) == 3
    assert "91 giây" in e.message


def test_main_model_server_busy_falls_back(monkeypatch, google):
    google.busy = ["gemini-3.6-flash"]
    r = ask(load_ai(monkeypatch, google))
    assert r["model"] == "gemini-3.1-flash-lite" and len(google.calls) == 2


def test_all_models_server_busy(monkeypatch, google):
    google.busy = ["gemini-3.6-flash", "gemini-3.1-flash-lite", "gemini-3.5-flash"]
    e = ask_error(load_ai(monkeypatch, google))
    assert google.slept == [2.0] and len(google.calls) == 4
    assert e.code == "unavailable" and e.status == 503 and "quá tải" in e.message


def test_busy_clears_after_wait(monkeypatch, google):
    google.busy = ["gemini-3.6-flash", "gemini-3.1-flash-lite", "gemini-3.5-flash"]
    google.on_sleep = lambda: google.busy.clear()
    r = ask(load_ai(monkeypatch, google))
    assert r["model"] == "gemini-3.6-flash" and len(google.calls) == 4


def test_busy_main_and_quota_fallbacks_waits_for_google_delay(monkeypatch, google):
    google.busy = ["gemini-3.6-flash"]
    google.quota = ["gemini-3.1-flash-lite", "gemini-3.5-flash"]
    google.retry_seconds = 4
    ask_error(load_ai(monkeypatch, google))
    assert google.slept and google.slept[0] >= 4 and len(google.calls) == 4


def test_multiple_keys(monkeypatch, google):
    google.quota = ["gemini-3.6-flash", "gemini-3.1-flash-lite", "gemini-3.5-flash"]
    google.retry_seconds = 90
    mod = load_ai(monkeypatch, google, GEMINI_API_KEYS="key2", GEMINI_MODEL_FALLBACKS="gemini-3.1-flash-lite")
    ask_error(mod)
    assert len(google.calls) == 4 and len({k for _, k in google.calls}) == 2

    google.calls.clear()
    google.quota = ["gemini-3.6-flash"]
    assert ask(mod)["model"] == "gemini-3.1-flash-lite"

    # Model quá tải phía Google thì không gọi lại bằng key khác (2 lượt + 1 lần thử lại)
    google.calls.clear()
    google.quota, google.busy = [], ["gemini-3.6-flash", "gemini-3.1-flash-lite"]
    ask_error(mod)
    assert len(google.calls) == 3


def test_bad_output_tries_next_model(monkeypatch, google):
    mod = load_ai(monkeypatch, google)

    async def create(key, model, request):
        google.calls.append((model, key))
        if model == "gemini-3.6-flash":
            return Interaction("đây là văn bản thường, không phải JSON")
        return Interaction('```json\n{"tra_loi":"ok"}\n```')

    monkeypatch.setattr(mod, "_create", create)
    r = ask(mod)
    assert r["model"] == "gemini-3.1-flash-lite" and models(google) == ["gemini-3.6-flash", "gemini-3.1-flash-lite"]
    assert r["data"]["tra_loi"] == "ok"


def test_queue_limits_concurrency(monkeypatch, google):
    mod = load_ai(monkeypatch, google, AI_MAX_CONCURRENT="3", AI_QUEUE_MAX="5")
    state = {"now": 0, "peak": 0}

    async def create(key, model, request):
        state["now"] += 1
        state["peak"] = max(state["peak"], state["now"])
        await asyncio.sleep(0.06)
        state["now"] -= 1
        return Interaction(json.dumps({"tra_loi": "ok"}))

    monkeypatch.setattr(mod, "_create", create)

    async def burst(n):
        return await asyncio.gather(*(mod.generate_json(system="x", prompt="y", schema=SCHEMA) for _ in range(n)),
                                    return_exceptions=True)

    results = asyncio.run(burst(8))
    assert state["peak"] == 3
    assert all(isinstance(r, dict) for r in results)
    assert mod.queue_status()["running"] == 0 and mod.queue_status()["waiting"] == 0

    results = asyncio.run(burst(12))
    busy = [r for r in results if isinstance(r, mod.AiError) and r.code == "busy"]
    assert len(busy) == 4 and busy[0].status == 429


def test_mock_provider_returns_copy(monkeypatch, google):
    mod = load_ai(monkeypatch, google, AI_PROVIDER="mock")
    sample = {"tra_loi": "mẫu"}
    r = asyncio.run(mod.generate_json(system="x", prompt="y", schema=SCHEMA, mock=sample))
    assert r["model"] == "mock" and r["data"] == sample and r["data"] is not sample
    assert not google.calls
