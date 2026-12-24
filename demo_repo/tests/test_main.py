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