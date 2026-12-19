"""Tasks module: create, list, filter, edit, change status and delete tasks."""
from flask import Blueprint, abort, flash, redirect, render_template, request, url_for

from .db import get_db

bp = Blueprint("tasks", __name__, url_prefix="/tasks")

PRIORITIES = ["low", "medium", "high"]
STATUSES = ["todo", "in_progress", "done"]


def validate_task(form):
    """Return (data, errors) for a submitted task form."""
    errors = []
    title = form.get("title", "").strip()
    priority = form.get("priority", "medium")
    status = form.get("status", "todo")
    category_id = form.get("category_id") or None

    if not title:
        errors.append("Title is required.")
    elif len(title) > 120:
        errors.append("Title must be 120 characters or fewer.")
    if priority not in PRIORITIES:
        errors.append("Invalid priority.")
    if status not in STATUSES:
        errors.append("Invalid status.")

    data = {
        "title": title,
        "description": form.get("description", "").strip(),
        "priority": priority,
        "status": status,
        "due_date": form.get("due_date") or None,
        "category_id": int(category_id) if category_id else None,
    }
    return data, errors


def get_task(task_id):
    task = get_db().execute("SELECT * FROM tasks WHERE id = ?", (task_id,)).fetchone()
    if task is None:
        abort(404)
    return task


def all_categories():
    return get_db().execute("SELECT * FROM categories ORDER BY name").fetchall()


@bp.route("/")
def list_tasks():
    status = request.args.get("status", "")
    category = request.args.get("category", "")
    query = (
        "SELECT t.*, c.name AS category_name, c.color AS category_color "
        "FROM tasks t LEFT JOIN categories c ON c.id = t.category_id WHERE 1=1"
    )
    params = []
    if status in STATUSES:
        query += " AND t.status = ?"
        params.append(status)
    if category.isdigit():
        query += " AND t.category_id = ?"
        params.append(int(category))
    query += " ORDER BY CASE t.priority WHEN 'high' THEN 0 WHEN 'medium' THEN 1 ELSE 2 END, t.id DESC"
    tasks = get_db().execute(query, params).fetchall()
    return render_template(
        "tasks/list.html", tasks=tasks, categories=all_categories(),
        statuses=STATUSES, current_status=status, current_category=category,
    )


@bp.route("/new", methods=["GET", "POST"])
def create_task():
    if request.method == "POST":
        data, errors = validate_task(request.form)
        if not errors:
            get_db().execute(
                "INSERT INTO tasks (title, description, priority, status, due_date, category_id) "
                "VALUES (:title, :description, :priority, :status, :due_date, :category_id)",
                data,
            )
            get_db().commit()
            flash("Task created.", "success")
            return redirect(url_for("tasks.list_tasks"))
        for e in errors:
            flash(e, "error")
    return render_template("tasks/form.html", task=None, categories=all_categories(),
                           priorities=PRIORITIES, statuses=STATUSES)


@bp.route("/<int:task_id>/edit", methods=["GET", "POST"])
def edit_task(task_id):
    task = get_task(task_id)
    if request.method == "POST":
        data, errors = validate_task(request.form)
        if not errors:
            data["id"] = task_id
            get_db().execute(
                "UPDATE tasks SET title=:title, description=:description, priority=:priority, "
                "status=:status, due_date=:due_date, category_id=:category_id WHERE id=:id",
                data,
            )
            get_db().commit()
            flash("Task updated.", "success")
            return redirect(url_for("tasks.list_tasks"))
        for e in errors:
            flash(e, "error")
    return render_template("tasks/form.html", task=task, categories=all_categories(),
                           priorities=PRIORITIES, statuses=STATUSES)


@bp.route("/<int:task_id>/status", methods=["POST"])
def change_status(task_id):
    get_task(task_id)
    status = request.form.get("status")
    if status not in STATUSES:
        abort(400)
    get_db().execute("UPDATE tasks SET status = ? WHERE id = ?", (status, task_id))
    get_db().commit()
    return redirect(request.referrer or url_for("tasks.list_tasks"))


@bp.route("/<int:task_id>/delete", methods=["POST"])
def delete_task(task_id):
    get_task(task_id)
    get_db().execute("DELETE FROM tasks WHERE id = ?", (task_id,))
    get_db().commit()
    flash("Task deleted.", "success")
    return redirect(url_for("tasks.list_tasks"))
