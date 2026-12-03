from __future__ import annotations

import json
import sqlite3
from pathlib import Path


class Store:
    def __init__(self, path: str = "paisaback.db") -> None:
        self.path = path
        self._init_db()

    def _conn(self) -> sqlite3.Connection:
        return sqlite3.connect(self.path)

    def _init_db(self) -> None:
        Path(self.path).parent.mkdir(parents=True, exist_ok=True)
        with self._conn() as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS audit_events (
                  id TEXT PRIMARY KEY,
                  failure_id TEXT NOT NULL,
                  stage TEXT NOT NULL,
                  actor TEXT NOT NULL,
                  detail TEXT NOT NULL,
                  at TEXT NOT NULL
                )
                """
            )
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS outbox (
                  id TEXT PRIMARY KEY,
                  failure_id TEXT NOT NULL,
                  channel TEXT NOT NULL,
                  message TEXT NOT NULL,
                  status TEXT NOT NULL,
                  provider TEXT NOT NULL
                )
                """
            )
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS actions (
                  idempotency_key TEXT PRIMARY KEY,
                  failure_id TEXT NOT NULL,
                  action_type TEXT NOT NULL,
                  attempt_no INTEGER NOT NULL,
                  status TEXT NOT NULL
                )
                """
            )
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS approvals (
                  id TEXT PRIMARY KEY,
                  failure_id TEXT NOT NULL,
                  action_type TEXT NOT NULL,
                  status TEXT NOT NULL,
                  reason TEXT NOT NULL
                )
                """
            )
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS failures (
                  id TEXT PRIMARY KEY,
                  state TEXT NOT NULL,
                  amount_paise INTEGER NOT NULL,
                  metadata TEXT NOT NULL
                )
                """
            )

    def add_audit(
        self, event_id: str, failure_id: str, stage: str, actor: str, detail: dict, at: str
    ) -> None:
        with self._conn() as conn:
            conn.execute(
                "INSERT INTO audit_events (id,failure_id,stage,actor,detail,at) VALUES (?,?,?,?,?,?)",
                (event_id, failure_id, stage, actor, json.dumps(detail), at),
            )

    def get_audit(self, failure_id: str) -> list[dict]:
        with self._conn() as conn:
            rows = conn.execute(
                "SELECT stage,actor,detail,at FROM audit_events WHERE failure_id=? ORDER BY at",
                (failure_id,),
            ).fetchall()
        return [
            {"stage": row[0], "actor": row[1], "detail": json.loads(row[2]), "at": row[3]}
            for row in rows
        ]

    def mark_action(
        self, idempotency_key: str, failure_id: str, action_type: str, attempt_no: int, status: str
    ) -> bool:
        try:
            with self._conn() as conn:
                conn.execute(
                    "INSERT INTO actions (idempotency_key,failure_id,action_type,attempt_no,status) VALUES (?,?,?,?,?)",
                    (idempotency_key, failure_id, action_type, attempt_no, status),
                )
            return True
        except sqlite3.IntegrityError:
            return False

    def add_outbox(
        self, outbox_id: str, failure_id: str, channel: str, message: str, status: str = "DELIVERED"
    ) -> None:
        with self._conn() as conn:
            conn.execute(
                "INSERT INTO outbox (id,failure_id,channel,message,status,provider) VALUES (?,?,?,?,?,?)",
                (outbox_id, failure_id, channel, message, status, "MOCK"),
            )

    def list_outbox(self) -> list[dict]:
        with self._conn() as conn:
            rows = conn.execute(
                "SELECT id,failure_id,channel,message,status,provider FROM outbox ORDER BY id"
            ).fetchall()
        return [
            {
                "id": row[0],
                "failure_id": row[1],
                "channel": row[2],
                "message": row[3],
                "status": row[4],
                "provider": row[5],
            }
            for row in rows
        ]

    def add_approval(
        self, approval_id: str, failure_id: str, action_type: str, reason: str
    ) -> None:
        with self._conn() as conn:
            conn.execute(
                "INSERT INTO approvals (id,failure_id,action_type,status,reason) VALUES (?,?,?,?,?)",
                (approval_id, failure_id, action_type, "PENDING", reason),
            )

    def set_approval_status(self, approval_id: str, status: str) -> None:
        with self._conn() as conn:
            conn.execute("UPDATE approvals SET status=? WHERE id=?", (status, approval_id))

    def save_failure(self, failure_id: str, state: str, amount_paise: int, metadata: dict) -> None:
        with self._conn() as conn:
            conn.execute(
                "INSERT OR REPLACE INTO failures (id,state,amount_paise,metadata) VALUES (?,?,?,?)",
                (failure_id, state, amount_paise, json.dumps(metadata)),
            )

    def list_failures(self) -> list[dict]:
        with self._conn() as conn:
            rows = conn.execute(
                "SELECT id,state,amount_paise,metadata FROM failures ORDER BY id"
            ).fetchall()
        return [
            {"id": row[0], "state": row[1], "amount_paise": row[2], "metadata": json.loads(row[3])}
            for row in rows
        ]

    def explain(self, failure_id: str) -> list[dict]:
        return self.get_audit(failure_id)

    def list_approvals(self) -> list[dict]:
        with self._conn() as conn:
            rows = conn.execute(
                "SELECT id,failure_id,action_type,status,reason FROM approvals ORDER BY id"
            ).fetchall()
        return [
            {
                "id": row[0],
                "failure_id": row[1],
                "action_type": row[2],
                "status": row[3],
                "reason": row[4],
            }
            for row in rows
        ]
