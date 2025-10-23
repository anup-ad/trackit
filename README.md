# TrackIt

TrackIt is a lightweight web application for tracking workouts. Each user can create an account, browse curated workouts grouped by primary muscle (sourced from MuscleWiki), save favourites to their profile, and log sets with repetitions and weight. A history view keeps previous entries easy to find.

## Features

- User registration and login with hashed passwords.
- Browse workouts by muscle group using data adapted from [MuscleWiki](https://musclewiki.com).
- Save preferred workouts to your personal dashboard.
- Log repetitions, weight, and notes for any saved workout.
- Review your recent activity at a glance or inspect the full training history.

## Getting started

1. **Install dependencies**

   ```bash
   python -m venv .venv
   source .venv/bin/activate
   pip install -r requirements.txt
   ```

2. **Run the development server**

   ```bash
   flask --app run:app run
   ```

   The application automatically initialises the SQLite database (stored in `instance/trackit.sqlite`) and seeds the workout library on first launch.

3. **Navigate to the app**

   Open your browser to [http://localhost:5000](http://localhost:5000) to register a new account and start tracking workouts.

## Project structure

```
app/
  __init__.py        # Flask application factory
  auth.py            # Authentication blueprint
  workout.py         # Workout browsing, tracking, and history views
  db.py              # SQLite helpers and seed logic
  data/
    schema.sql       # Database schema definition
    musclewiki_workouts.json  # Curated list of workouts
  templates/         # Jinja templates for the UI
  static/            # Stylesheet and static assets
run.py                # Entry point for running the app
requirements.txt      # Python dependencies
```

## Notes

- For production deployments, remember to set a secure `TRACKIT_SECRET` environment variable.
- The included workouts are a curated subset designed to keep the application lightweight and focused.
