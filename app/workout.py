from datetime import datetime
from typing import Any

from flask import (
    Blueprint,
    Response,
    flash,
    g,
    redirect,
    render_template,
    request,
    url_for,
)

from .auth import login_required
from .db import ensure_seed_data, get_db

bp = Blueprint("workout", __name__)


@bp.before_app_request
def ensure_workouts_seeded() -> None:
    ensure_seed_data()


@bp.route("/")
def index() -> Response:
    if g.get("user") is None:
        return redirect(url_for("auth.login"))
    return redirect(url_for("workout.dashboard"))


@bp.route("/dashboard")
@login_required
def dashboard() -> str:
    db = get_db()
    user_workouts = db.execute(
        """
        SELECT uw.id as user_workout_id, w.id as workout_id, w.name, w.primary_muscle,
               w.difficulty, w.equipment
        FROM user_workouts uw
        JOIN workouts w ON w.id = uw.workout_id
        WHERE uw.user_id = ?
        ORDER BY w.primary_muscle, w.name
        """,
        (g.user["id"],),
    ).fetchall()

    recent_logs = db.execute(
        """
        SELECT wl.id, wl.logged_at, wl.repetitions, wl.weight, w.name, w.primary_muscle
        FROM workout_logs wl
        JOIN workouts w ON w.id = wl.workout_id
        WHERE wl.user_id = ?
        ORDER BY wl.logged_at DESC
        LIMIT 5
        """,
        (g.user["id"],),
    ).fetchall()

    return render_template(
        "dashboard.html",
        user_workouts=user_workouts,
        recent_logs=recent_logs,
    )


@bp.route("/workouts")
@login_required
def workouts() -> str:
    db = get_db()
    muscles = db.execute(
        "SELECT DISTINCT primary_muscle FROM workouts ORDER BY primary_muscle"
    ).fetchall()

    selected_muscle = request.args.get("muscle", type=str)
    if selected_muscle:
        workouts = db.execute(
            """
            SELECT id, name, difficulty, equipment, primary_muscle, reference_url
            FROM workouts
            WHERE primary_muscle = ?
            ORDER BY name
            """,
            (selected_muscle,),
        ).fetchall()
    else:
        workouts = db.execute(
            "SELECT id, name, difficulty, equipment, primary_muscle, reference_url FROM workouts ORDER BY primary_muscle, name"
        ).fetchall()

    user_workout_ids = {
        row["workout_id"]
        for row in db.execute(
            "SELECT workout_id FROM user_workouts WHERE user_id = ?", (g.user["id"],)
        ).fetchall()
    }

    return render_template(
        "workouts.html",
        muscles=[m["primary_muscle"] for m in muscles],
        workouts=workouts,
        selected_muscle=selected_muscle,
        user_workout_ids=user_workout_ids,
    )


@bp.route("/workouts/<int:workout_id>/save", methods=("POST",))
@login_required
def save_workout(workout_id: int) -> Response:
    db = get_db()
    existing = db.execute(
        "SELECT id FROM user_workouts WHERE user_id = ? AND workout_id = ?",
        (g.user["id"], workout_id),
    ).fetchone()
    if existing is None:
        db.execute(
            "INSERT INTO user_workouts (user_id, workout_id) VALUES (?, ?)",
            (g.user["id"], workout_id),
        )
        db.commit()
        flash("Workout added to your profile.")
    else:
        flash("Workout already in your profile.", "info")
    return redirect(request.referrer or url_for("workout.workouts"))


@bp.route("/track/<int:workout_id>", methods=("GET", "POST"))
@login_required
def track(workout_id: int) -> str | Response:
    db = get_db()
    workout = db.execute(
        "SELECT id, name, primary_muscle FROM workouts WHERE id = ?",
        (workout_id,),
    ).fetchone()
    if workout is None:
        flash("Workout not found.", "error")
        return redirect(url_for("workout.workouts"))

    saved = db.execute(
        "SELECT id FROM user_workouts WHERE user_id = ? AND workout_id = ?",
        (g.user["id"], workout_id),
    ).fetchone()
    if saved is None:
        db.execute(
            "INSERT INTO user_workouts (user_id, workout_id) VALUES (?, ?)",
            (g.user["id"], workout_id),
        )
        db.commit()

    if request.method == "POST":
        repetitions = request.form.get("repetitions", type=int)
        weight = request.form.get("weight", type=float)
        notes = request.form.get("notes", "").strip()
        if repetitions is None or repetitions <= 0:
            flash("Please provide a positive repetition count.", "error")
        else:
            db.execute(
                """
                INSERT INTO workout_logs (user_id, workout_id, repetitions, weight, notes, logged_at)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (
                    g.user["id"],
                    workout_id,
                    repetitions,
                    weight,
                    notes if notes else None,
                    datetime.utcnow().isoformat(timespec="seconds"),
                ),
            )
            db.commit()
            flash("Workout logged!")
            return redirect(url_for("workout.history"))

    return render_template("track.html", workout=workout)


@bp.route("/history")
@login_required
def history() -> str:
    db = get_db()
    logs = db.execute(
        """
        SELECT wl.id, wl.logged_at, wl.repetitions, wl.weight, wl.notes,
               w.name as workout_name, w.primary_muscle
        FROM workout_logs wl
        JOIN workouts w ON w.id = wl.workout_id
        WHERE wl.user_id = ?
        ORDER BY wl.logged_at DESC
        """,
        (g.user["id"],),
    ).fetchall()

    grouped: dict[str, list[Any]] = {}
    for log in logs:
        date_key = log["logged_at"][:10]
        grouped.setdefault(date_key, []).append(log)

    return render_template("history.html", grouped_logs=grouped)


def init_app(app) -> None:
    app.register_blueprint(bp)
