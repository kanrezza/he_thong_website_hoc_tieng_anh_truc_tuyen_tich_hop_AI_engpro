"""Kết nối PostgreSQL, giữ cùng cách viết truy vấn với db.js để chép SQL từ server.js gần như nguyên văn.

    rows   = await db.query("SELECT * FROM users WHERE id=?", [uid])          # list[dict]
    user   = await db.query_one("SELECT * FROM users WHERE id=?", [uid])      # dict | None
    result = await db.query("INSERT INTO ... RETURNING id", [...])            # result.insert_id
    result = await db.query("UPDATE ...", [...])                              # result.affected_rows

    async with db.transaction() as tx:      # BEGIN ... COMMIT, lỗi thì ROLLBACK
        await tx.query("UPDATE ...", [...])

Quy ước giống db.js:
- Dấu ? là tham số; tham số là list/tuple (dùng cho "IN (?)") được bung thành nhiều tham số.
- Không dùng dấu ? làm ký tự thường bên trong câu SQL; cần so sánh chuỗi có ? thì truyền qua tham số.
- Dấu % trong câu SQL (ví dụ LIKE '%a%') được tự thoát, viết bình thường.
- COUNT(*) (bigint) trả về int, NUMERIC trả về float thay vì Decimal.
"""
from __future__ import annotations

import sys

from contextlib import asynccontextmanager
from dataclasses import dataclass, field
from typing import Any, AsyncIterator, Sequence

from psycopg import AsyncConnection
from psycopg.rows import dict_row
from psycopg.types.numeric import FloatLoader
from psycopg_pool import AsyncConnectionPool

from . import config

Params = Sequence[Any] | None


@dataclass
class Result:
    """Kết quả của INSERT/UPDATE/DELETE, tương ứng { insertId, affectedRows, rows } của db.js."""
    insert_id: Any = None
    affected_rows: int = 0
    rows: list[dict] = field(default_factory=list)


def to_postgres(sql: str, params: Params = None) -> tuple[str, list[Any]]:
    """Đổi câu SQL kiểu ? sang %s của psycopg, bung tham số dạng list/tuple."""
    params = list(params or [])
    values: list[Any] = []
    out: list[str] = []
    i = 0
    for ch in sql:
        if ch == "?":
            p = params[i] if i < len(params) else None
            i += 1
            if isinstance(p, (list, tuple)):
                out.append(",".join(["%s"] * len(p)))
                values.extend(p)
            else:
                out.append("%s")
                values.append(p)
        elif ch == "%":
            out.append("%%")
        else:
            out.append(ch)
    return "".join(out), values


async def _run(conn: AsyncConnection, sql: str, params: Params) -> list[dict] | Result:
    text, values = to_postgres(sql, params)
    async with conn.cursor(row_factory=dict_row) as cur:
        await cur.execute(text, values)
        rows = await cur.fetchall() if cur.description else []
        command = (cur.statusmessage or "").split(" ", 1)[0]
        if command == "SELECT":
            return rows
        return Result(
            insert_id=rows[0].get("id") if rows else None,
            affected_rows=max(cur.rowcount, 0),
            rows=rows,
        )


class Conn:
    """Một kết nối đang mở (dùng trong transaction)."""

    def __init__(self, conn: AsyncConnection):
        self.raw = conn

    async def query(self, sql: str, params: Params = None) -> list[dict] | Result:
        return await _run(self.raw, sql, params)

    async def query_one(self, sql: str, params: Params = None) -> dict | None:
        rows = await self.query(sql, params)
        rows = rows.rows if isinstance(rows, Result) else rows
        return rows[0] if rows else None


async def _configure(conn: AsyncConnection) -> None:
    conn.adapters.register_loader("numeric", FloatLoader)


_pool: AsyncConnectionPool | None = None


def pool() -> AsyncConnectionPool:
    if _pool is None:
        raise RuntimeError("Chưa mở pool kết nối PostgreSQL (db.open() chưa được gọi)")
    return _pool


async def open() -> None:
    global _pool
    if _pool is not None:
        return
    _pool = AsyncConnectionPool(
        config.database_conninfo(),
        min_size=1,
        max_size=10,
        open=False,
        configure=_configure,
        # Múi giờ Việt Nam để các thống kê theo ngày, tháng tính đúng (giống db.js)
        kwargs={"autocommit": True, "options": f"-c timezone={config.DB_TIMEZONE}"},
    )
    # Như bản Node: CSDL chưa sẵn sàng thì vẫn mở máy chủ, pool tự thử kết nối lại ở nền
    await _pool.open(wait=False)
    try:
        await _pool.wait(timeout=15)
    except Exception as e:  # noqa: BLE001
        print("⚠️  Không kết nối được PostgreSQL:", e, file=sys.stderr, flush=True)


async def close() -> None:
    global _pool
    if _pool is not None:
        await _pool.close()
        _pool = None


async def query(sql: str, params: Params = None) -> list[dict] | Result:
    async with pool().connection() as conn:
        return await _run(conn, sql, params)


async def query_one(sql: str, params: Params = None) -> dict | None:
    async with pool().connection() as conn:
        return await Conn(conn).query_one(sql, params)


@asynccontextmanager
async def transaction() -> AsyncIterator[Conn]:
    async with pool().connection() as conn:
        async with conn.transaction():
            yield Conn(conn)
