import os
import sqlite3
from flask import g

DB_PATH = os.environ.get("DB_PATH", "finance_tracker.db")


def get_db() -> sqlite3.Connection:
    # Get a request-scoped DB connection (Flask best practice).
    if "db" not in g:
        conn = sqlite3.connect(DB_PATH)
        conn.row_factory = sqlite3.Row
        g.db = conn
    return g.db


def close_db(exception=None):
    db = g.pop("db", None)
    if db is not None:
        db.close()


def init_db():
    # Create tables + indexes if they do not exist.
    db = get_db()
    schema_path = os.path.join(os.path.dirname(__file__), "schema.sql")
    with open(schema_path, "r", encoding="utf-8") as f:
        db.executescript(f.read())
    db.commit()
