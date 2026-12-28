"""PostgreSQL repository with embedded SQLite fallback for zero-setup demos.

Enforces the critical invariant: the same technician slot cannot be booked twice
via UNIQUE(technician_id, visit_date, time_slot).
"""

from __future__ import annotations

import json
import sqlite3
from pathlib import Path
from typing import Any, Optional

import psycopg
from psycopg.rows import dict_row

from src.config import DATABASE_URL, PROJECT_ROOT


SQLITE_SCHEMA = """
CREATE TABLE IF NOT EXISTS customers (
    customer_id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    phone TEXT NOT NULL UNIQUE,
    language_pref TEXT NOT NULL DEFAULT 'en',
    do_not_call INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS technicians (
    technician_id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    phone TEXT NOT NULL,
    skills TEXT NOT NULL DEFAULT '[]'
);

CREATE TABLE IF NOT EXISTS visits (
    visit_id TEXT PRIMARY KEY,
    customer_id TEXT NOT NULL REFERENCES customers(customer_id),
    appliance_type TEXT NOT NULL,
    visit_date TEXT NOT NULL,
    booked_slot TEXT NOT NULL,
    assigned_technician_id TEXT REFERENCES technicians(technician_id),
    address_landmark TEXT,
    appliance_problem TEXT,
    status TEXT NOT NULL DEFAULT 'pending_confirmation',
    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS waiting_list (
    wait_id TEXT PRIMARY KEY,
    customer_id TEXT NOT NULL REFERENCES customers(customer_id),
    appliance_type TEXT NOT NULL,
    preferred_slot TEXT NOT NULL,
    address_landmark TEXT,
    priority INTEGER NOT NULL,
    status TEXT NOT NULL DEFAULT 'waiting'
);

CREATE TABLE IF NOT EXISTS call_responses (
    response_id INTEGER PRIMARY KEY AUTOINCREMENT,
    visit_id TEXT NOT NULL REFERENCES visits(visit_id),
    customer_id TEXT NOT NULL REFERENCES customers(customer_id),
    dtmf_key TEXT NOT NULL,
    outcome TEXT NOT NULL,
    agent_reply TEXT NOT NULL,
    recorded_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS final_schedule (
    schedule_id INTEGER PRIMARY KEY AUTOINCREMENT,
    visit_date TEXT NOT NULL,
    time_slot TEXT NOT NULL,
    technician_id TEXT NOT NULL REFERENCES technicians(technician_id),
    visit_id TEXT REFERENCES visits(visit_id),
    wait_id TEXT REFERENCES waiting_list(wait_id),
    customer_id TEXT NOT NULL REFERENCES customers(customer_id),
    source TEXT NOT NULL,
    decision_reason TEXT NOT NULL,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT uq_technician_date_slot UNIQUE (technician_id, visit_date, time_slot),
    CONSTRAINT uq_final_schedule_visit UNIQUE (visit_id)
);
"""


class PostgresRepo:
    """Relational repository supporting PostgreSQL (primary) and SQLite (fallback)."""

    def __init__(
        self,
        dsn: str = DATABASE_URL,
        force_sqlite: bool = False,
        sqlite_path: Optional[Path] = None,
    ) -> None:
        self.dsn = dsn
        self.backend_name = "postgresql"
        self._pg_conn: Optional[psycopg.Connection] = None
        self._sqlite_conn: Optional[sqlite3.Connection] = None

        if not force_sqlite:
            try:
                self._pg_conn = psycopg.connect(dsn, connect_timeout=2, row_factory=dict_row)
                self._pg_conn.autocommit = True
            except Exception:
                self._pg_conn = None

        if self._pg_conn is None:
            self.backend_name = "sqlite-fallback"
            db_path = sqlite_path or (PROJECT_ROOT / "outputs" / "local_repair_service.db")
            db_path.parent.mkdir(parents=True, exist_ok=True)
            self._sqlite_conn = sqlite3.connect(str(db_path), timeout=15.0, check_same_thread=False)
            self._sqlite_conn.row_factory = sqlite3.Row
            try:
                self._sqlite_conn.execute("PRAGMA busy_timeout=15000;")
                self._sqlite_conn.execute("PRAGMA journal_mode=WAL;")
            except sqlite3.OperationalError:
                pass

    def close(self) -> None:
        if self._pg_conn is not None:
            self._pg_conn.close()
        if self._sqlite_conn is not None:
            self._sqlite_conn.close()

    def init_and_seed(self, reset: bool = True) -> None:
        """Initialize schema and seed mock data (10 visits, 3 techs, 4 waitlist)."""
        if not reset:
            try:
                existing = self._fetchone("SELECT COUNT(*) AS cnt FROM visits")
                if existing and int(existing["cnt"]) > 0:
                    return
            except Exception:
                pass

        mock_path = PROJECT_ROOT / "data" / "mock_data.json"
        mock = json.loads(mock_path.read_text(encoding="utf-8"))

        if self._pg_conn is not None:
            schema_sql = (PROJECT_ROOT / "db" / "postgres" / "schema.sql").read_text(encoding="utf-8")
            with self._pg_conn.cursor() as cur:
                if reset:
                    cur.execute(
                        "TRUNCATE TABLE final_schedule, call_responses, waiting_list, visits, technicians, customers RESTART IDENTITY CASCADE;"
                    )
                cur.execute(schema_sql)
        else:
            assert self._sqlite_conn is not None
            cur = self._sqlite_conn.cursor()
            if reset:
                for tbl in ("final_schedule", "call_responses", "waiting_list", "visits", "technicians", "customers"):
                    cur.execute(f"DROP TABLE IF EXISTS {tbl};")
            cur.executescript(SQLITE_SCHEMA)
            self._sqlite_conn.commit()

        # Insert technicians
        for t in mock["technicians"]:
            self._execute(
                """
                INSERT INTO technicians (technician_id, name, phone, skills)
                VALUES (%s, %s, %s, %s)
                ON CONFLICT DO NOTHING
                """,
                (
                    t["technician_id"],
                    t["name"],
                    t["phone"],
                    t["skills"] if self._pg_conn else json.dumps(t["skills"]),
                ),
            )

        # Insert customers from visits + waiting list
        for v in mock["visits"]:
            self._execute(
                """
                INSERT INTO customers (customer_id, name, phone, language_pref)
                VALUES (%s, %s, %s, %s)
                ON CONFLICT DO NOTHING
                """,
                (v["customer_id"], v["customer_name"], v["phone"], v["language_pref"]),
            )
            self._execute(
                """
                INSERT INTO visits (
                    visit_id, customer_id, appliance_type, visit_date,
                    booked_slot, assigned_technician_id, address_landmark
                )
                VALUES (%s, %s, %s, %s, %s, %s, %s)
                ON CONFLICT DO NOTHING
                """,
                (
                    v["visit_id"],
                    v["customer_id"],
                    v["appliance_type"],
                    mock["visit_date"],
                    v["booked_slot"],
                    v["assigned_technician_id"],
                    v["address_landmark"],
                ),
            )

        for w in mock["waiting_list"]:
            self._execute(
                """
                INSERT INTO customers (customer_id, name, phone, language_pref)
                VALUES (%s, %s, %s, 'en')
                ON CONFLICT DO NOTHING
                """,
                (w["customer_id"], w["customer_name"], w["phone"]),
            )
            self._execute(
                """
                INSERT INTO waiting_list (
                    wait_id, customer_id, appliance_type, preferred_slot, address_landmark, priority
                )
                VALUES (%s, %s, %s, %s, %s, %s)
                ON CONFLICT DO NOTHING
                """,
                (
                    w["wait_id"],
                    w["customer_id"],
                    w["appliance_type"],
                    w["preferred_slot"],
                    w["address_landmark"],
                    w["priority"],
                ),
            )

    def _q(self, sql: str) -> str:
        """Convert %s placeholders to ? when running on SQLite fallback."""
        return sql if self._pg_conn is not None else sql.replace("%s", "?")

    def _execute(self, sql: str, params: tuple[Any, ...] = ()) -> None:
        q = self._q(sql)
        if self._pg_conn is not None:
            with self._pg_conn.cursor() as cur:
                cur.execute(q, params)
        else:
            assert self._sqlite_conn is not None
            self._sqlite_conn.execute(q, params)
            self._sqlite_conn.commit()

    def _fetchall(self, sql: str, params: tuple[Any, ...] = ()) -> list[dict[str, Any]]:
        q = self._q(sql)
        if self._pg_conn is not None:
            with self._pg_conn.cursor() as cur:
                cur.execute(q, params)
                return list(cur.fetchall())
        assert self._sqlite_conn is not None
        cur = self._sqlite_conn.execute(q, params)
        return [dict(row) for row in cur.fetchall()]

    def _fetchone(self, sql: str, params: tuple[Any, ...] = ()) -> Optional[dict[str, Any]]:
        rows = self._fetchall(sql, params)
        return rows[0] if rows else None

    def record_call_response(
        self,
        visit_id: str,
        customer_id: str,
        dtmf_key: str,
        outcome: str,
        agent_reply: str,
    ) -> None:
        self._execute(
            """
            INSERT INTO call_responses (visit_id, customer_id, dtmf_key, outcome, agent_reply)
            VALUES (%s, %s, %s, %s, %s)
            """,
            (visit_id, customer_id, dtmf_key, outcome, agent_reply),
        )

    def update_visit_status(
        self,
        visit_id: str,
        status: str,
        appliance_problem: Optional[str] = None,
        address_landmark: Optional[str] = None,
        booked_slot: Optional[str] = None,
        assigned_technician_id: Optional[str] = None,
    ) -> None:
        self._execute(
            """
            UPDATE visits
            SET status = %s,
                appliance_problem = COALESCE(%s, appliance_problem),
                address_landmark = COALESCE(%s, address_landmark),
                booked_slot = COALESCE(%s, booked_slot),
                assigned_technician_id = COALESCE(%s, assigned_technician_id),
                updated_at = CURRENT_TIMESTAMP
            WHERE visit_id = %s
            """,
            (status, appliance_problem, address_landmark, booked_slot, assigned_technician_id, visit_id),
        )

    def mark_do_not_call(self, customer_id: str, visit_id: str) -> None:
        val = True if self._pg_conn is not None else 1
        self._execute("UPDATE customers SET do_not_call = %s WHERE customer_id = %s", (val, customer_id))
        self.update_visit_status(visit_id, "do_not_call")

    def is_slot_taken(self, technician_id: str, visit_date: str, time_slot: str) -> bool:
        row = self._fetchone(
            """
            SELECT 1 AS taken FROM final_schedule
            WHERE technician_id = %s AND visit_date = %s AND time_slot = %s
            """,
            (technician_id, visit_date, time_slot),
        )
        return row is not None

    def get_existing_booking_for_visit(self, visit_id: str) -> Optional[dict[str, Any]]:
        return self._fetchone(
            """
            SELECT fs.*, t.name AS technician_name
            FROM final_schedule fs
            JOIN technicians t ON fs.technician_id = t.technician_id
            WHERE fs.visit_id = %s
            """,
            (visit_id,),
        )

    def find_free_technician(
        self, visit_date: str, time_slot: str, appliance_type: str = "", preferred_tech_id: Optional[str] = None
    ) -> Optional[dict[str, Any]]:
        """Find an unbooked technician for (visit_date, time_slot), preferring skill match."""
        techs = self._fetchall("SELECT technician_id, name, skills FROM technicians ORDER BY technician_id")
        taken_rows = self._fetchall(
            "SELECT technician_id FROM final_schedule WHERE visit_date = %s AND time_slot = %s",
            (visit_date, time_slot),
        )
        taken = {r["technician_id"] for r in taken_rows}
        free = [t for t in techs if t["technician_id"] not in taken]
        if not free:
            return None

        # Prefer already-assigned technician if free
        if preferred_tech_id:
            for t in free:
                if t["technician_id"] == preferred_tech_id:
                    return t

        # Otherwise prefer skill match
        app_lower = (appliance_type or "").lower()
        for t in free:
            skills = t["skills"] if isinstance(t["skills"], list) else json.loads(t["skills"])
            if any(s.lower() in app_lower or app_lower in s.lower() for s in skills):
                return t
        return free[0]

    def get_available_slots(self, visit_date: str) -> list[str]:
        from src.config import CANONICAL_SLOTS

        available = []
        for slot in CANONICAL_SLOTS:
            if self.find_free_technician(visit_date, slot) is not None:
                available.append(slot)
        return available

    def book_final_slot(
        self,
        visit_date: str,
        time_slot: str,
        technician_id: str,
        customer_id: str,
        source: str,
        decision_reason: str,
        visit_id: Optional[str] = None,
        wait_id: Optional[str] = None,
    ) -> bool:
        """Insert into final_schedule; returns False if UNIQUE constraint would be violated."""
        if self.is_slot_taken(technician_id, visit_date, time_slot):
            return False
        try:
            self._execute(
                """
                INSERT INTO final_schedule (
                    visit_date, time_slot, technician_id, visit_id, wait_id,
                    customer_id, source, decision_reason
                )
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
                """,
                (visit_date, time_slot, technician_id, visit_id, wait_id, customer_id, source, decision_reason),
            )
            return True
        except (psycopg.errors.UniqueViolation, sqlite3.IntegrityError):
            return False

    def promote_from_waitlist(self, visit_date: str, freed_slot: str, freed_tech_id: str) -> Optional[dict[str, Any]]:
        """Promote the highest-priority waiting list customer into a freed slot."""
        if self.is_slot_taken(freed_tech_id, visit_date, freed_slot):
            return None

        waiters = self._fetchall(
            """
            SELECT wl.wait_id, wl.customer_id, c.name AS customer_name, c.do_not_call,
                   wl.appliance_type, wl.preferred_slot, wl.address_landmark, wl.priority
            FROM waiting_list wl
            JOIN customers c ON wl.customer_id = c.customer_id
            WHERE wl.status = 'waiting' AND (c.do_not_call = FALSE OR c.do_not_call = 0)
            ORDER BY CASE WHEN wl.preferred_slot = %s THEN 0 ELSE 1 END, wl.priority ASC
            """,
            (freed_slot,),
        )
        if not waiters:
            return None

        chosen = waiters[0]
        reason = f"Promoted {chosen['wait_id']} ({chosen['customer_name']}) into freed {freed_slot} slot."
        booked = self.book_final_slot(
            visit_date=visit_date,
            time_slot=freed_slot,
            technician_id=freed_tech_id,
            customer_id=chosen["customer_id"],
            source="waitlist_promoted",
            decision_reason=reason,
            wait_id=chosen["wait_id"],
        )
        if not booked:
            return None
        self._execute("UPDATE waiting_list SET status = 'promoted' WHERE wait_id = %s", (chosen["wait_id"],))
        return chosen

    def get_tomorrows_schedule_by_technician(self, visit_date: str) -> list[dict[str, Any]]:
        """Demo SQL query: list tomorrow's final schedule ordered by technician."""
        return self._fetchall(
            """
            SELECT
                t.technician_id,
                t.name AS technician_name,
                fs.visit_date,
                fs.time_slot,
                c.name AS customer_name,
                c.phone AS customer_phone,
                COALESCE(v.appliance_type, wl.appliance_type) AS appliance,
                COALESCE(v.address_landmark, wl.address_landmark) AS landmark,
                fs.source,
                fs.decision_reason
            FROM final_schedule fs
            JOIN technicians t ON fs.technician_id = t.technician_id
            JOIN customers c ON fs.customer_id = c.customer_id
            LEFT JOIN visits v ON fs.visit_id = v.visit_id
            LEFT JOIN waiting_list wl ON fs.wait_id = wl.wait_id
            WHERE fs.visit_date = %s
            ORDER BY t.technician_id, fs.time_slot
            """,
            (visit_date,),
        )

    def list_visits(self) -> list[dict[str, Any]]:
        return self._fetchall(
            """
            SELECT v.*, c.name AS customer_name, c.phone, c.language_pref, c.do_not_call
            FROM visits v
            JOIN customers c ON v.customer_id = c.customer_id
            ORDER BY v.visit_id
            """
        )

    def list_call_responses(self) -> list[dict[str, Any]]:
        return self._fetchall("SELECT * FROM call_responses ORDER BY response_id")
