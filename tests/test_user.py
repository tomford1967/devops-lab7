import os

# Settings читает переменные при импорте, поэтому задаём их заранее
os.environ.setdefault("DB_ADDR", "localhost")
os.environ.setdefault("DB_USER", "test")
os.environ.setdefault("DB_PASSWORD", "test")
os.environ.setdefault("DB_NAME", "test")

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from user_backend.__main__ import app
from user_backend.db import session
from user_backend.models.base import Base

URL = "/api/v1/users"
USER = {"name": "Ivan", "age": 20, "male": True}

client = TestClient(app)


@pytest.fixture(autouse=True)
def test_db(monkeypatch):
    """Вместо PostgreSQL каждый тест получает чистую SQLite в памяти."""
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    monkeypatch.setattr(session, "_session", sessionmaker(bind=engine))
    yield
    engine.dispose()


def create_user() -> int:
    response = client.post(f"{URL}/", json=USER)
    assert response.status_code == 201
    return response.json()


def test_get_existed_user():
    user_id = create_user()
    response = client.get(f"{URL}/{user_id}")
    assert response.status_code == 200
    assert response.json() == {"id": user_id, **USER}


def test_get_unexisted_user():
    response = client.get(f"{URL}/999")
    assert response.status_code == 404
    assert response.json() == {"detail": "User not found"}


def test_get_all_users():
    first, second = create_user(), create_user()
    response = client.get(f"{URL}/")
    assert response.status_code == 200
    assert [user["id"] for user in response.json()] == [first, second]


def test_create_user_with_invalid_data():
    response = client.post(f"{URL}/", json={"name": "Ivan"})
    assert response.status_code == 422


def test_update_user_name():
    user_id = create_user()
    response = client.put(f"{URL}/{user_id}", json={"name": "Ivan Updated"})
    assert response.status_code == 204
    user = client.get(f"{URL}/{user_id}").json()
    assert user == {"id": user_id, **USER, "name": "Ivan Updated"}


def test_update_unexisted_user():
    response = client.put(f"{URL}/999", json={"name": "Nobody"})
    assert response.status_code == 404


def test_delete_user():
    user_id = create_user()
    response = client.delete(URL, params={"user_id": user_id})
    assert response.status_code == 204
    assert client.get(f"{URL}/{user_id}").status_code == 404


def test_delete_unexisted_user():
    response = client.delete(URL, params={"user_id": 999})
    assert response.status_code == 404
