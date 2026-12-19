"""Dashboard module: summary statistics for all tasks."""
from flask import Blueprint, render_template

from .db import get_db

bp = Blueprint("dashboard", __name__)


def get_stats():
    db = get_db()
    total = db.execute("SELECT COUNT(*) FROM tasks").fetchone()[0]
    by_status = {row["status"]: row["n"] for row in
                 db.execute("SELECT status, COUNT(*) AS n FROM tasks GROUP BY status")}
    done = by_status.get("done", 0)
    return {
        "total": total,
        "todo": by_status.get("todo", 0),
        "in_progress": by_status.get("in_progress", 0),
        "done": done,
        "completion": round(done * 100 / total) if total else 0,
        "high_priority_open": db.execute(
            "SELECT COUNT(*) FROM tasks WHERE priority = 'high' AND status != 'done'").fetchone()[0],
    }


@bp.route("/")
def index():
    recent = get_db().execute(
        "SELECT t.*, c.name AS category_name, c.color AS category_color FROM tasks t "
        "LEFT JOIN categories c ON c.id = t.category_id ORDER BY t.id DESC LIMIT 5"
    ).fetchall()
    return render_template("dashboard.html", stats=get_stats(), recent=recent)
