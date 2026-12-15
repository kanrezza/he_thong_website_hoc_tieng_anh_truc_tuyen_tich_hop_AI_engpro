"""Thông báo trong chuông (bảng notifications), chuyển từ notify()/notifyAdmins() của server.js."""
from __future__ import annotations

import sys

from . import db


async def notify(user_id: int, *, type: str, title: str, body: str | None = None,
                 link: str | None = None, dedupe_key: str | None = None) -> None:
    try:
        await db.query(
            """INSERT INTO notifications (user_id, type, title, body, link, dedupe_key) VALUES (?,?,?,?,?,?)
               ON CONFLICT (user_id, dedupe_key) DO NOTHING""",
            [user_id, type, str(title)[:200], body, link, dedupe_key],
        )
    except Exception as e:  # noqa: BLE001
        print(f"Không tạo được thông báo: {e}", file=sys.stderr, flush=True)


async def notify_admins(**payload) -> None:
    """Gửi thông báo tới mọi tài khoản admin đang hoạt động."""
    admins = await db.query("SELECT id FROM users WHERE role='admin' AND status='active' AND deleted_at IS NULL")
    for admin in admins:
        await notify(admin["id"], **payload)
