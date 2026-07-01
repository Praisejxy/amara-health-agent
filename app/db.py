"""
CockroachDB connection layer.

CockroachDB is wire-compatible with PostgreSQL, so we use psycopg directly --
no special driver needed. Connection pooling matters here because this same
module backs both the FastAPI dev server (long-lived pool) and the Lambda
handler (pool reused across warm invocations).
"""
from contextlib import contextmanager

from psycopg_pool import ConnectionPool

from app.config import settings

_pool: ConnectionPool | None = None


def get_pool() -> ConnectionPool:
    global _pool
    if _pool is None:
        _pool = ConnectionPool(
            conninfo=settings.cockroach_database_url,
            min_size=1,
            max_size=5,
            kwargs={"autocommit": True},
        )
    return _pool


@contextmanager
def get_cursor():
    pool = get_pool()
    with pool.connection() as conn:
        with conn.cursor() as cur:
            yield cur
