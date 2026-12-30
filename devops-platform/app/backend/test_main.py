"""
Unit tests for Task Manager API.

All DB calls are mocked — no database required.
Run with: pytest test_main.py -v
"""
import os
from unittest.mock import MagicMock, patch

os.environ.setdefault("DATABASE_URL", "postgresql://test:test@localhost/test")

# Patch psycopg2.connect before importing app so init_db() does not fail.
_mock_conn = MagicMock()
_mock_cur = MagicMock()
_mock_cur.fetchone.return_value = None
_mock_cur.fetchall.return_value = []
_mock_conn.cursor.return_value = _mock_cur

with patch("psycopg2.connect", return_value=_mock_conn):
    from fastapi.testclient import TestClient
    from main import app

client = TestClient(app)


# ── helpers ────────────────────────────────────────────────────────────────

def _mock_get_conn(fetchone=None, fetchall=None):
    """Return a context-manager-compatible mock for get_conn()."""
    conn = MagicMock()
    cur = MagicMock()
    cur.fetchone.return_value = fetchone
    cur.fetchall.return_value = fetchall or []
    conn.cursor.return_value = cur
    return conn


# ── health ─────────────────────────────────────────────────────────────────

def test_health():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


# ── list tasks ─────────────────────────────────────────────────────────────

def test_list_tasks_empty():
    with patch("main.get_conn", return_value=_mock_get_conn(fetchall=[])):
        response = client.get("/tasks")
    assert response.status_code == 200
    assert response.json() == []


def test_list_tasks_returns_all():
    rows = [
        {"id": 1, "title": "Buy milk", "done": False},
        {"id": 2, "title": "Walk dog", "done": True},
    ]
    with patch("main.get_conn", return_value=_mock_get_conn(fetchall=rows)):
        response = client.get("/tasks")
    assert response.status_code == 200
    data = response.json()
    assert len(data) == 2
    assert data[0]["title"] == "Buy milk"
    assert data[1]["done"] is True


# ── create task ────────────────────────────────────────────────────────────

def test_create_task_returns_201():
    new_task = {"id": 1, "title": "Buy milk", "done": False}
    with patch("main.get_conn", return_value=_mock_get_conn(fetchone=new_task)):
        response = client.post("/tasks", json={"title": "Buy milk"})
    assert response.status_code == 201
    data = response.json()
    assert data["id"] == 1
    assert data["title"] == "Buy milk"
    assert data["done"] is False


def test_create_task_missing_title_returns_422():
    response = client.post("/tasks", json={})
    assert response.status_code == 422


def test_create_task_empty_string_accepted_by_schema():
    # Empty string is valid in this schema (no min_length constraint).
    # Verify the endpoint accepts it and returns 201.
    new_task = {"id": 2, "title": "", "done": False}
    with patch("main.get_conn", return_value=_mock_get_conn(fetchone=new_task)):
        response = client.post("/tasks", json={"title": ""})
    assert response.status_code == 201


# ── delete task ────────────────────────────────────────────────────────────

def test_delete_existing_task_returns_204():
    with patch("main.get_conn", return_value=_mock_get_conn(fetchone=(1,))):
        response = client.delete("/tasks/1")
    assert response.status_code == 204


def test_delete_nonexistent_task_returns_404():
    with patch("main.get_conn", return_value=_mock_get_conn(fetchone=None)):
        response = client.delete("/tasks/999")
    assert response.status_code == 404
    assert response.json()["detail"] == "Task not found"
