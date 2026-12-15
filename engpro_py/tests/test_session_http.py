import base64
import hashlib
import hmac
from datetime import date, datetime, timezone
from urllib.parse import quote

from app import config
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
