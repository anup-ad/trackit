import json
import sqlite3
from pathlib import Path
from typing import Any, Iterable

from flask import current_app, g


def get_db() -> sqlite3.Connection:
    if "db" not in g:
        db_path = current_app.config["DATABASE"]
        conn = sqlite3.connect(db_path)
        conn.row_factory = sqlite3.Row
        g.db = conn
    return g.db


def close_db(_: Any = None) -> None:
    db = g.pop("db", None)
    if db is not None:
        db.close()


def init_db() -> None:
    db = get_db()
    schema_path = Path(current_app.root_path) / "data" / "schema.sql"
    with schema_path.open("r", encoding="utf-8") as schema_file:
        db.executescript(schema_file.read())
    db.commit()


def ensure_seed_data() -> None:
    db = get_db()
    cursor = db.execute("SELECT COUNT(1) as count FROM workouts")
    count = cursor.fetchone()["count"]
    if count:
        return

    data_path = Path(current_app.root_path) / "data" / "musclewiki_workouts.json"
    with data_path.open("r", encoding="utf-8") as data_file:
        workouts: Iterable[dict[str, Any]] = json.load(data_file)

    for workout in workouts:
        db.execute(
            "INSERT INTO workouts (name, primary_muscle, difficulty, equipment, reference_url)"
            " VALUES (?, ?, ?, ?, ?)",
            (
                workout["name"],
                workout["primary_muscle"],
                workout.get("difficulty"),
                workout.get("equipment"),
                workout.get("reference_url"),
            ),
        )
    db.commit()


def init_app(app) -> None:
    app.teardown_appcontext(close_db)

    @app.cli.command("init-db")
    def init_db_command() -> None:
        init_db()
        ensure_seed_data()
        print("Initialized the database.")
