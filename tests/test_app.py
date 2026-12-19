"""Automated tests run by both the Jenkins and the GitHub Actions pipelines.

To demonstrate a FAILED BUILD (Scenario B), change an expected value in one of these
tests (e.g. expect status 201 in test_health), push it, watch the pipeline fail, then revert.
"""
import pytest

from app import create_app


@pytest.fixture
def app(tmp_path):
    return create_app({"TESTING": True, "DATABASE": str(tmp_path / "test.db"), "APP_VERSION": "test"})


@pytest.fixture
def client(app):
    return app.test_client()


def add_task(client, **overrides):
    data = {"title": "Write report", "description": "", "priority": "high", "status": "todo",
            "due_date": "", "category_id": ""}
    data.update(overrides)
    return client.post("/tasks/new", data=data, follow_redirects=True)


# ---------- Health ----------
def test_health(client):
    resp = client.get("/health")
    assert resp.status_code == 200
    assert resp.get_json() == {"status": "ok", "database": "ok", "version": "test", "environment": "development"}


# ---------- Dashboard ----------
def test_dashboard_empty(client):
    resp = client.get("/")
    assert resp.status_code == 200
    assert b"Dashboard" in resp.data
    assert b"No tasks yet" in resp.data


def test_dashboard_stats(client, app):
    add_task(client, title="A", status="done")
    add_task(client, title="B", status="todo")
    from app.dashboard import get_stats
    with app.app_context():
        stats = get_stats()
    assert stats["total"] == 2
    assert stats["done"] == 1
    assert stats["completion"] == 50
    assert stats["high_priority_open"] == 1


# ---------- Tasks ----------
def test_create_task(client):
    resp = add_task(client, title="Deploy to Azure")
    assert resp.status_code == 200
    assert b"Task created." in resp.data
    assert b"Deploy to Azure" in resp.data


def test_create_task_requires_title(client):
    resp = add_task(client, title="   ")
    assert b"Title is required." in resp.data
    assert b"Task created." not in resp.data


def test_create_task_rejects_bad_priority(client):
    resp = add_task(client, priority="urgent")
    assert b"Invalid priority." in resp.data


def test_edit_task(client):
    add_task(client, title="Old title")
    resp = client.post("/tasks/1/edit", data={"title": "New title", "priority": "low", "status": "in_progress"},
                       follow_redirects=True)
    assert b"Task updated." in resp.data
    assert b"New title" in resp.data
    assert b"Old title" not in resp.data


def test_change_status_and_filter(client):
    add_task(client, title="Finish Dockerfile")
    add_task(client, title="Write Jenkinsfile")
    client.post("/tasks/1/status", data={"status": "done"})
    resp = client.get("/tasks/?status=done")
    assert b"Finish Dockerfile" in resp.data
    assert b"Write Jenkinsfile" not in resp.data


def test_change_status_invalid(client):
    add_task(client)
    assert client.post("/tasks/1/status", data={"status": "nope"}).status_code == 400


def test_delete_task(client):
    add_task(client, title="Temporary")
    resp = client.post("/tasks/1/delete", follow_redirects=True)
    assert b"Task deleted." in resp.data
    assert b"Temporary" not in resp.data


def test_missing_task_returns_404(client):
    assert client.get("/tasks/999/edit").status_code == 404


# ---------- Categories ----------
def test_default_categories(client):
    resp = client.get("/categories/")
    for name in (b"Work", b"Personal", b"Study"):
        assert name in resp.data


def test_create_category_and_duplicate(client):
    resp = client.post("/categories/", data={"name": "DevOps", "color": "#123456"}, follow_redirects=True)
    assert b"Category &#39;DevOps&#39; created." in resp.data
    resp = client.post("/categories/", data={"name": "DevOps", "color": "#123456"}, follow_redirects=True)
    assert b"already exists" in resp.data


def test_filter_tasks_by_category(client):
    add_task(client, title="Work item", category_id="1")
    add_task(client, title="Home item", category_id="2")
    resp = client.get("/tasks/?category=1")
    assert b"Work item" in resp.data
    assert b"Home item" not in resp.data


def test_delete_category_keeps_tasks(client):
    add_task(client, title="Keep me", category_id="1")
    client.post("/categories/1/delete")
    resp = client.get("/tasks/")
    assert b"Keep me" in resp.data
