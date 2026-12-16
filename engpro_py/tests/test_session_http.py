import base64
import hashlib
import hmac
from datetime import date, datetime, timezone
from types import SimpleNamespace
from urllib.parse import quote

from fastapi import Response

from app import config, db, session
from app.http import dumps
from app.session import sign, unsign


def test_sign_matches_cookie_signature_of_node():
    # cookie-signature (Node): 's:' + sid + '.' + base64(HMAC-SHA256(sid, secret)) bỏ dấu '='
    sid = "abc123_-XYZ"
    mac = base64.b64encode(hmac.new(config.SESSION_SECRET.encode(), sid.encode(), hashlib.sha256).digest()).decode().rstrip("=")
    assert sign(sid) == f"s:{sid}.{mac}"


def test_unsign_roundtrip_and_tamper():
    cookie = quote(sign("phien-thu"), safe="")
    assert unsign(cookie) == "phien-thu"
    assert unsign(cookie.replace("phien", "phieN")) is None
    assert unsign("khong-ky") is None


def test_json_dates_like_node():
    aware = datetime(2026, 12, 10, 8, 5, 3, 123456, tzinfo=timezone.utc)
    assert dumps({"t": aware}) == '{"t":"2026-12-10T08:05:03.123Z"}'
    assert dumps({"v": "Tiếng Việt"}) == '{"v":"Tiếng Việt"}'
    out = dumps({"d": date(2026, 1, 5)})
    assert out.startswith('{"d":"2026-01-0') and out.endswith('.000Z"}')


async def _save(monkeypatch, stored: bool, **changes):
    """Lưu một phiên đã có mã; `stored` là phiên còn trong CSDL hay vừa bị yêu cầu khác xóa."""
    queries = []

    async def query(sql, params=None):
        queries.append(sql)
        return db.Result(affected_rows=int(stored))
    monkeypatch.setattr(session.db, "query", query)
    s = session.Session("sid-cu", {"user": {"id": 3}})
    s.update(changes)
    request, response = SimpleNamespace(state=SimpleNamespace(session=s), url=SimpleNamespace(scheme="http")), Response()
    await session.save(request, response)
    return queries, response.headers.get("set-cookie")


async def test_logout_is_not_undone_by_a_running_request(monkeypatch):
    """Đăng xuất trong lúc một yêu cầu khác chưa xong: yêu cầu đó không được ghi lại phiên đã xóa."""
    for changes in ({}, {"x": 1}):
        queries, cookie = await _save(monkeypatch, stored=False, **changes)
        assert len(queries) == 1 and queries[0].startswith("UPDATE") and cookie is None


async def test_active_session_is_extended(monkeypatch):
    queries, cookie = await _save(monkeypatch, stored=True)
    assert "sess=" not in queries[0] and cookie.startswith("connect.sid=")
