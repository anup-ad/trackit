import os
from pathlib import Path
from flask import Flask

from . import db, auth, workout


def create_app():
    app = Flask(__name__)
    app.config.from_mapping(
        SECRET_KEY=os.environ.get("TRACKIT_SECRET", "dev"),
        DATABASE=os.path.join(app.instance_path, "trackit.sqlite"),
    )

    os.makedirs(app.instance_path, exist_ok=True)

    db.init_app(app)
    auth.init_app(app)
    workout.init_app(app)

    @app.route("/health")
    def health_check():
        return {"status": "ok"}

    with app.app_context():
        db_path = Path(app.config["DATABASE"])
        if not db_path.exists():
            db.init_db()
        db.ensure_seed_data()

    return app
