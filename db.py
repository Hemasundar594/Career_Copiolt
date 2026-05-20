import json
import sqlite3
from pathlib import Path
from typing import Any

import pandas as pd

from config import BASE_DIR, DATABASE_PATH


class Database:
    def __init__(self, path: Path = DATABASE_PATH):
        self.path = path
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.init_db()

    def connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.path)
        conn.row_factory = sqlite3.Row
        return conn

    def init_db(self) -> None:
        schema = (BASE_DIR / "database" / "schema.sql").read_text(encoding="utf-8")
        with self.connect() as conn:
            conn.executescript(schema)

    def insert_job(self, job: dict[str, Any]) -> int:
        keys = ["source", "title", "company", "location", "description", "recruiter_email", "skills_required", "url"]
        values = [job.get(key) for key in keys]
        with self.connect() as conn:
            cur = conn.execute(
                f"INSERT INTO jobs ({','.join(keys)}) VALUES ({','.join(['?'] * len(keys))})",
                values,
            )
            return int(cur.lastrowid)

    def insert_resume(self, file_name: str, original_text: str, parsed: dict[str, Any]) -> int:
        with self.connect() as conn:
            cur = conn.execute(
                "INSERT INTO resumes (file_name, original_text, parsed_json) VALUES (?, ?, ?)",
                (file_name, original_text, json.dumps(parsed)),
            )
            return int(cur.lastrowid)

    def insert_application(self, payload: dict[str, Any]) -> int:
        keys = [
            "job_id",
            "resume_id",
            "company",
            "role",
            "date_applied",
            "status",
            "follow_up_date",
            "recruiter_contact",
            "notes",
            "tailored_resume_path",
            "email_path",
        ]
        values = [payload.get(key) for key in keys]
        with self.connect() as conn:
            cur = conn.execute(
                f"INSERT INTO applications ({','.join(keys)}) VALUES ({','.join(['?'] * len(keys))})",
                values,
            )
            return int(cur.lastrowid)

    def upsert_recruiter(self, payload: dict[str, Any]) -> int:
        with self.connect() as conn:
            existing = conn.execute("SELECT id FROM recruiters WHERE email = ?", (payload.get("email"),)).fetchone()
            if existing:
                return int(existing["id"])
            cur = conn.execute(
                "INSERT INTO recruiters (name, company, email, phone, notes) VALUES (?, ?, ?, ?, ?)",
                (
                    payload.get("name"),
                    payload.get("company"),
                    payload.get("email"),
                    payload.get("phone"),
                    payload.get("notes"),
                ),
            )
            return int(cur.lastrowid)

    def table(self, name: str) -> pd.DataFrame:
        if name not in {"jobs", "applications", "resumes", "recruiters"}:
            raise ValueError("Unsupported table")
        with self.connect() as conn:
            return pd.read_sql_query(f"SELECT * FROM {name} ORDER BY id DESC", conn)
