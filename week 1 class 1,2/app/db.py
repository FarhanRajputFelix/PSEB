import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional


class TicketDB:
    def __init__(self, db_path: str | Path = "tickets.db") -> None:
        self.db_path = str(db_path)
        self._init_db()

    def _connect(self) -> sqlite3.Connection:
        connection = sqlite3.connect(self.db_path)
        connection.row_factory = sqlite3.Row
        return connection

    def _init_db(self) -> None:
        parent = Path(self.db_path).parent
        parent.mkdir(parents=True, exist_ok=True)
        with self._connect() as connection:
            connection.execute(
                """
                CREATE TABLE IF NOT EXISTS tickets (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    title TEXT NOT NULL,
                    description TEXT NOT NULL DEFAULT '',
                    priority TEXT NOT NULL,
                    status TEXT NOT NULL,
                    created_at TEXT NOT NULL
                )
                """
            )

    def create_ticket(self, title: str, description: str, priority: str) -> dict:
        created_at = datetime.now(timezone.utc).isoformat()
        with self._connect() as connection:
            cursor = connection.execute(
                "INSERT INTO tickets (title, description, priority, status, created_at) VALUES (?, ?, ?, ?, ?)",
                (title, description, priority, "open", created_at),
            )
            ticket_id = cursor.lastrowid
        return self.get_ticket(ticket_id)

    def list_tickets(self) -> list[dict]:
        with self._connect() as connection:
            rows = connection.execute("SELECT * FROM tickets ORDER BY id DESC").fetchall()
        return [dict(row) for row in rows]

    def get_ticket(self, ticket_id: int) -> Optional[dict]:
        with self._connect() as connection:
            row = connection.execute("SELECT * FROM tickets WHERE id = ?", (ticket_id,)).fetchone()
        return dict(row) if row else None

    def update_ticket(self, ticket_id: int, status: Optional[str] = None, priority: Optional[str] = None) -> Optional[dict]:
        current = self.get_ticket(ticket_id)
        if current is None:
            return None

        if status is not None:
            current["status"] = status
        if priority is not None:
            current["priority"] = priority

        with self._connect() as connection:
            connection.execute(
                "UPDATE tickets SET status = ?, priority = ? WHERE id = ?",
                (current["status"], current["priority"], ticket_id),
            )
        return self.get_ticket(ticket_id)
