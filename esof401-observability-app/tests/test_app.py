from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)


def test_health():
    res = client.get("/health")
    assert res.status_code == 200
    assert res.json() == {"status": "ok"}


def test_create_and_list_notes():
    create_res = client.post("/notes", json={"title": "Test", "content": "İlk not"})
    assert create_res.status_code == 201
    assert create_res.json()["title"] == "Test"

    list_res = client.get("/notes")
    assert list_res.status_code == 200
    assert len(list_res.json()) >= 1


def test_bad_request_on_empty_title():
    res = client.post("/notes", json={"title": "   ", "content": "İçerik"})
    assert res.status_code == 400
