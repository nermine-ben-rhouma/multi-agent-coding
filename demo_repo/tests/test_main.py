from fastapi.testclient import TestClient

from app import main

client = TestClient(main.app)


def setup_function():
    main.tasks.clear()
    main.next_id = 1


def test_list_empty():
    r = client.get("/tasks")
    assert r.status_code == 200
    assert r.json() == []


def test_create_task():
    r = client.post("/tasks", json={"title": "Écrire le rapport"})
    assert r.status_code == 201
    assert r.json()["id"] == 1
    assert r.json()["done"] is False


def test_get_task():
    client.post("/tasks", json={"title": "A"})
    r = client.get("/tasks/1")
    assert r.status_code == 200
    assert r.json()["title"] == "A"


def test_get_missing_task():
    assert client.get("/tasks/99").status_code == 404


def test_mark_task_done():
    client.post("/tasks", json={"title": "B"})
    r = client.patch("/tasks/1/done")
    assert r.status_code == 200
    assert r.json()["done"] is True


def test_mark_missing_task_done():
    r = client.patch("/tasks/99/done")
    assert r.status_code == 404
