"""连接管理与迁移。"""

from __future__ import annotations

import sqlite3
import threading
from contextlib import contextmanager
from pathlib import Path
from typing import Iterator

from walseg.store.schema import SCHEMA_SQL


class SqliteStore:
    def __init__(self, path: Path) -> None:
        self.path = path
        self._tls = threading.local()
        self._init_db()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.path, check_same_thread=False)
        conn.row_factory = sqlite3.Row
        return conn

    def _init_db(self) -> None:
        with self._connect() as conn:
            conn.executescript(SCHEMA_SQL)
            conn.commit()

    @contextmanager
    def shared_connection(self) -> Iterator[sqlite3.Connection]:
        """作业级连接复用：上下文内所有 execute/fetch 共用同一连接。

        用于投喂等单次作业内的多表记账，避免每条记录都开关一次 SQLite 连接。
        按线程隔离，配合 check_same_thread=False 支持并发作业各自持有连接。
        """
        existing = getattr(self._tls, "conn", None)
        if existing is not None:
            # 已在复用区（嵌套调用），直接共享且不负责关闭。
            yield existing
            return
        conn = self._connect()
        self._tls.conn = conn
        try:
            yield conn
            conn.commit()
        finally:
            self._tls.conn = None
            conn.close()

    @contextmanager
    def connection(self) -> Iterator[sqlite3.Connection]:
        shared = getattr(self._tls, "conn", None)
        if shared is not None:
            yield shared
            return
        conn = self._connect()
        try:
            yield conn
            conn.commit()
        finally:
            conn.close()

    def execute(self, sql: str, params: tuple = ()) -> None:
        with self.connection() as conn:
            conn.execute(sql, params)

    def fetchone(self, sql: str, params: tuple = ()) -> sqlite3.Row | None:
        with self.connection() as conn:
            cur = conn.execute(sql, params)
            return cur.fetchone()

    def fetchall(self, sql: str, params: tuple = ()) -> list[sqlite3.Row]:
        with self.connection() as conn:
            cur = conn.execute(sql, params)
            return list(cur.fetchall())
