from __future__ import annotations

import json
import sqlite3
from contextlib import contextmanager
from pathlib import Path
from typing import Iterator, Protocol

from .models import ActionItem


class ActionRepository(Protocol):
    def save(self, action: ActionItem) -> None: ...
    def get(self, action_id: str) -> ActionItem | None: ...
    def list(self) -> list[ActionItem]: ...
    def clear(self) -> None: ...


class MemoryActionRepository:
    def __init__(self) -> None:
        self._items: dict[str, ActionItem] = {}

    def save(self, action: ActionItem) -> None:
        self._items[action.id] = action

    def get(self, action_id: str) -> ActionItem | None:
        return self._items.get(action_id)

    def list(self) -> list[ActionItem]:
        return list(self._items.values())

    def clear(self) -> None:
        self._items.clear()


class SQLiteActionRepository:
    """Small durable store; action JSON keeps schema evolution simple for a demo."""

    def __init__(self, path: str | Path) -> None:
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._initialize()

    @contextmanager
    def _connection(self) -> Iterator[sqlite3.Connection]:
        connection = sqlite3.connect(self.path)
        connection.row_factory = sqlite3.Row
        try:
            yield connection
            connection.commit()
        finally:
            connection.close()

    def _initialize(self) -> None:
        with self._connection() as connection:
            connection.execute(
                """
                CREATE TABLE IF NOT EXISTS actions (
                    id TEXT PRIMARY KEY,
                    status TEXT NOT NULL,
                    due_at TEXT,
                    updated_at TEXT NOT NULL,
                    payload TEXT NOT NULL
                )
                """
            )
            connection.execute(
                "CREATE INDEX IF NOT EXISTS idx_actions_due_at ON actions(due_at)"
            )

    def save(self, action: ActionItem) -> None:
        payload = json.dumps(action.to_dict(), ensure_ascii=False)
        with self._connection() as connection:
            connection.execute(
                """
                INSERT INTO actions(id, status, due_at, updated_at, payload)
                VALUES (?, ?, ?, ?, ?)
                ON CONFLICT(id) DO UPDATE SET
                    status=excluded.status,
                    due_at=excluded.due_at,
                    updated_at=excluded.updated_at,
                    payload=excluded.payload
                """,
                (
                    action.id,
                    action.status.value,
                    action.due_at.isoformat() if action.due_at else None,
                    action.updated_at.isoformat(),
                    payload,
                ),
            )

    def get(self, action_id: str) -> ActionItem | None:
        with self._connection() as connection:
            row = connection.execute(
                "SELECT payload FROM actions WHERE id = ?", (action_id,)
            ).fetchone()
        return ActionItem.from_dict(json.loads(row["payload"])) if row else None

    def list(self) -> list[ActionItem]:
        with self._connection() as connection:
            rows = connection.execute("SELECT payload FROM actions").fetchall()
        return [ActionItem.from_dict(json.loads(row["payload"])) for row in rows]

    def clear(self) -> None:
        with self._connection() as connection:
            connection.execute("DELETE FROM actions")
