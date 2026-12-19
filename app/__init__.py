"""Task Manager - a small Flask application used for the DevOps/Azure course project.

Modules:
  * Dashboard  (app/dashboard.py)  - summary statistics
  * Tasks      (app/tasks.py)      - create / list / update / complete / delete tasks
  * Categories (app/categories.py) - group tasks into categories
  * Health     (app/health.py)     - /health endpoint used by the CI/CD pipelines and Azure
"""
import os

from flask import Flask

from . import db


def create_app(test_config=None):
    app = Flask(__name__)

    # All configuration comes from environment variables (no secrets in the code).
    app.config.from_mapping(
        SECRET_KEY=os.environ.get("SECRET_KEY", "dev-only-change-me"),
        DATABASE=os.environ.get("DATABASE_PATH", os.path.join(app.instance_path, "tasks.db")),
        APP_VERSION=os.environ.get("APP_VERSION", "local"),
        APP_ENV=os.environ.get("APP_ENV", "development"),
    )
    if test_config:
        app.config.update(test_config)

    os.makedirs(os.path.dirname(app.config["DATABASE"]) or ".", exist_ok=True)

    db.init_app(app)
    with app.app_context():
        db.init_db()

    from . import categories, dashboard, health, tasks

    app.register_blueprint(dashboard.bp)
    app.register_blueprint(tasks.bp)
    app.register_blueprint(categories.bp)
    app.register_blueprint(health.bp)

    @app.context_processor
    def inject_globals():
        return {"app_version": app.config["APP_VERSION"], "app_env": app.config["APP_ENV"]}

    return app
