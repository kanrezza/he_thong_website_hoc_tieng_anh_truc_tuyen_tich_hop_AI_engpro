"""Cấu hình đọc từ biến môi trường.

Giống bản Node: ứng dụng KHÔNG tự đọc tệp .env. Khi chạy tay, uvicorn nạp .env bằng
`--env-file ../.env`; khi chạy bộ kiểm thử, run-suite.sh truyền biến trực tiếp. Nhờ vậy
cấu hình thật (SMTP, khóa Gemini...) không lọt vào lần chạy kiểm thử.
"""
import os
import sys
from pathlib import Path

# Thư mục gốc dự án (chứa pages/, js/, uploads/, db/)
ROOT = Path(__file__).resolve().parents[2]

IS_PRODUCTION = os.environ.get("NODE_ENV") == "production" or os.environ.get("APP_ENV") == "production"
TRUST_PROXY = os.environ.get("TRUST_PROXY") in ("1", "true")
DB_TIMEZONE = os.environ.get("DB_TIMEZONE", "Asia/Ho_Chi_Minh")
APP_URL = os.environ.get("APP_URL", "").rstrip("/")

_DEV_SECRET = "engpro-dev-secret-only-for-local-development"


def _session_secret() -> str:
    secret = os.environ.get("SESSION_SECRET", "")
    if len(secret) >= 32:
        return secret
    if IS_PRODUCTION:
        print("❌  Thiếu SESSION_SECRET (ít nhất 32 ký tự). Tạo bằng: "
              "python -c \"import secrets; print(secrets.token_hex(48))\"", file=sys.stderr)
        sys.exit(1)
    print("⚠️  Chưa đặt SESSION_SECRET trong .env, đang dùng khóa tạm chỉ dành cho máy phát triển.", file=sys.stderr)
    return _DEV_SECRET


SESSION_SECRET = _session_secret()


def database_conninfo() -> str:
    """Chuỗi kết nối: ưu tiên DATABASE_URL, nếu không có thì ghép từ các biến PG*."""
    from psycopg.conninfo import make_conninfo

    url = os.environ.get("DATABASE_URL")
    if url:
        return url
    return make_conninfo(
        host=os.environ.get("PGHOST", "127.0.0.1"),
        port=int(os.environ.get("PGPORT") or 5432),
        user=os.environ.get("PGUSER", "postgres"),
        password=os.environ.get("PGPASSWORD", ""),
        dbname=os.environ.get("PGDATABASE", "engpro"),
    )
