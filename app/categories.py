"""Categories module: create, list and delete task categories."""
import re
import sqlite3

from flask import Blueprint, abort, flash, redirect, render_template, request, url_for

from .db import get_db

bp = Blueprint("categories", __name__, url_prefix="/categories")

COLOR_RE = re.compile(r"^#[0-9a-fA-F]{6}$")


@bp.route("/", methods=["GET", "POST"])
def list_categories():
    db = get_db()
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        color = request.form.get("color", "#4f46e5")
        if not name:
            flash("Category name is required.", "error")
        elif not COLOR_RE.match(color):
            flash("Invalid color.", "error")
        else:
            try:
                db.execute("INSERT INTO categories (name, color) VALUES (?, ?)", (name, color))
                db.commit()
                flash(f"Category '{name}' created.", "success")
            except sqlite3.IntegrityError:
                flash(f"Category '{name}' already exists.", "error")
        return redirect(url_for("categories.list_categories"))

    categories = db.execute(
        "SELECT c.*, COUNT(t.id) AS task_count FROM categories c "
        "LEFT JOIN tasks t ON t.category_id = c.id GROUP BY c.id ORDER BY c.name"
    ).fetchall()
    return render_template("categories/list.html", categories=categories)


@bp.route("/<int:category_id>/delete", methods=["POST"])
def delete_category(category_id):
    db = get_db()
    if db.execute("SELECT id FROM categories WHERE id = ?", (category_id,)).fetchone() is None:
        abort(404)
    db.execute("DELETE FROM categories WHERE id = ?", (category_id,))
    db.commit()
    flash("Category deleted. Its tasks are now uncategorised.", "success")
    return redirect(url_for("categories.list_categories"))
