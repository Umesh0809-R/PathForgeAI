"""SQLite database connection manager for CareerSphere AI."""

from contextlib import contextmanager
from pathlib import Path
import sqlite3
from typing import Any, Dict, Iterable, List, Optional

import config


class DatabaseManager:
    """Manages SQLite connections, schema initialization, and CRUD helpers."""

    def __init__(self, db_path: Optional[Path] = None):
        self.db_path = Path(db_path) if db_path else config.DB_PATH
        self.db_path.parent.mkdir(parents=True, exist_ok=True)

    @contextmanager
    def connection(self):
        """Yield a SQLite connection with foreign keys enabled and dict-like rows."""
        conn = sqlite3.connect(str(self.db_path), timeout=15.0)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON;")
        try:
            yield conn
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()

    def init_db(self, schema_path: Optional[Path] = None) -> None:
        """Create database tables from schema.sql and run lightweight column migrations."""
        schema_file = Path(schema_path) if schema_path else config.SCHEMA_PATH
        sql_script = schema_file.read_text(encoding="utf-8")
        with self.connection() as conn:
            conn.executescript(sql_script)
            cols = {
                row["name"]
                for row in conn.execute("PRAGMA table_info(users)").fetchall()
            }
            if "password_hash" not in cols:
                conn.execute(
                    "ALTER TABLE users ADD COLUMN password_hash TEXT NOT NULL DEFAULT ''"
                )

    def query_all(self, sql: str, params: Iterable[Any] = ()) -> List[Dict[str, Any]]:
        """Execute a SELECT query and return all rows as dictionaries."""
        with self.connection() as conn:
            rows = conn.execute(sql, tuple(params)).fetchall()
            return [dict(row) for row in rows]

    def query_one(self, sql: str, params: Iterable[Any] = ()) -> Optional[Dict[str, Any]]:
        """Execute a SELECT query and return a single row as a dictionary."""
        with self.connection() as conn:
            row = conn.execute(sql, tuple(params)).fetchone()
            return dict(row) if row is not None else None

    def execute(self, sql: str, params: Iterable[Any] = ()) -> int:
        """Execute an INSERT/UPDATE/DELETE statement and return lastrowid or rowcount."""
        with self.connection() as conn:
            cursor = conn.execute(sql, tuple(params))
            return cursor.lastrowid if cursor.lastrowid else cursor.rowcount

    def executemany(self, sql: str, param_list: List[Iterable[Any]]) -> int:
        """Execute a parameterized batch statement."""
        with self.connection() as conn:
            cursor = conn.executemany(sql, param_list)
            return cursor.rowcount


_default_db: Optional[DatabaseManager] = None


def get_db(db_path: Optional[Path] = None) -> DatabaseManager:
    """Return a DatabaseManager instance (singleton for default path)."""
    global _default_db
    if db_path is not None:
        return DatabaseManager(db_path)
    if _default_db is None:
        _default_db = DatabaseManager()
    return _default_db
