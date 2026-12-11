from typing import Any, Dict, List, Optional
import psycopg2
from psycopg2.extras import RealDictCursor
from config import DBConfig
from models import Complaint


class DatabaseManager:
    """Handles PostgreSQL connection and CRUD operations via psycopg2 (Task 7)."""

    def __init__(self, config: DBConfig | None = None) -> None:
        self.config = config or DBConfig()
        self._conn: Optional[psycopg2.extensions.connection] = None

    def connect(self) -> psycopg2.extensions.connection:
        if self._conn is None or self._conn.closed:
            self._conn = psycopg2.connect(
                host=self.config.host,
                port=self.config.port,
                dbname=self.config.dbname,
                user=self.config.user,
                password=self.config.password,
                connect_timeout=5,  # FIX: don't freeze the GUI forever if DB is down
            )
        return self._conn

    def close(self) -> None:
        if self._conn and not self._conn.closed:
            self._conn.close()

    def initialize_schema(self) -> None:
        create_sql = """
        CREATE TABLE IF NOT EXISTS complaints (
            tracking_id VARCHAR(32) PRIMARY KEY,
            citizen_name VARCHAR(120) NOT NULL,
            citizen_phone VARCHAR(40) NOT NULL,
            district VARCHAR(120) NOT NULL,
            category VARCHAR(50) NOT NULL,
            title VARCHAR(200) NOT NULL,
            description TEXT NOT NULL,
            severity INTEGER NOT NULL CHECK (severity BETWEEN 1 AND 5),
            status VARCHAR(40) NOT NULL,
            priority INTEGER NOT NULL DEFAULT 0,
            department VARCHAR(150) NOT NULL,
            created_at VARCHAR(40) NOT NULL
        );
        """
        users_sql = """
        CREATE TABLE IF NOT EXISTS users (
            username VARCHAR(50) PRIMARY KEY,
            full_name VARCHAR(120) NOT NULL,
            role VARCHAR(20) NOT NULL CHECK (role IN ('admin', 'officer')),
            salt VARCHAR(64) NOT NULL,
            password_hash VARCHAR(128) NOT NULL,
            created_at TIMESTAMP NOT NULL DEFAULT NOW()
        );
        """
        conn = self.connect()
        with conn:
            with conn.cursor() as cur:
                cur.execute(create_sql)
                cur.execute(users_sql)

    # ---------------- users (login) ----------------
    def count_users(self) -> int:
        conn = self.connect()
        with conn:
            with conn.cursor() as cur:
                cur.execute("SELECT COUNT(*) FROM users;")
                return cur.fetchone()[0]

    def get_user(self, username: str) -> Optional[Dict[str, Any]]:
        conn = self.connect()
        with conn:
            with conn.cursor(cursor_factory=RealDictCursor) as cur:
                cur.execute("SELECT * FROM users WHERE username = %s;", (username,))
                row = cur.fetchone()
        return dict(row) if row else None

    def insert_user(self, username: str, full_name: str, role: str, salt: str, password_hash: str) -> None:
        conn = self.connect()
        with conn:
            with conn.cursor() as cur:
                cur.execute(
                    "INSERT INTO users (username, full_name, role, salt, password_hash) "
                    "VALUES (%s, %s, %s, %s, %s);",
                    (username, full_name, role, salt, password_hash),
                )

    def insert_complaint(self, complaint: Complaint) -> None:
        sql = """
        INSERT INTO complaints (
            tracking_id, citizen_name, citizen_phone, district,
            category, title, description, severity, status,
            priority, department, created_at
        ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s);
        """
        d = complaint.to_dict()
        conn = self.connect()
        with conn:
            with conn.cursor() as cur:
                cur.execute(sql, (
                    d["tracking_id"], d["citizen_name"], d["citizen_phone"],
                    d["district"], d["category"], d["title"], d["description"],
                    d["severity"], d["status"], d["priority"], d["department"],
                    d["created_at"],
                ))

    def fetch_all_complaints(self) -> List[Dict[str, Any]]:
        sql = "SELECT * FROM complaints ORDER BY created_at DESC, tracking_id DESC;"
        conn = self.connect()
        # FIX: wrap in `with conn` so the read transaction is closed instead of
        # being left "idle in transaction" on the server.
        with conn:
            with conn.cursor(cursor_factory=RealDictCursor) as cur:
                cur.execute(sql)
                rows = cur.fetchall()
        return [dict(r) for r in rows]

    def update_complaint(self, complaint: Complaint) -> None:
        sql = """
        UPDATE complaints
        SET citizen_name = %s, citizen_phone = %s, district = %s,
            category = %s, title = %s, description = %s, severity = %s,
            status = %s, priority = %s, department = %s
        WHERE tracking_id = %s;
        """
        d = complaint.to_dict()
        conn = self.connect()
        with conn:
            with conn.cursor() as cur:
                cur.execute(sql, (
                    d["citizen_name"], d["citizen_phone"], d["district"],
                    d["category"], d["title"], d["description"], d["severity"],
                    d["status"], d["priority"], d["department"], d["tracking_id"],
                ))
                # FIX: original silently "succeeded" even if no row matched.
                if cur.rowcount == 0:
                    raise KeyError(f"Complaint {d['tracking_id']} no longer exists in the database.")

    def delete_complaint(self, tracking_id: str) -> None:
        sql = "DELETE FROM complaints WHERE tracking_id = %s;"
        conn = self.connect()
        with conn:
            with conn.cursor() as cur:
                cur.execute(sql, (tracking_id,))
