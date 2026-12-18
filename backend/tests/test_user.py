
import os

os.environ["DB_ADDR"] = "localhost"
os.environ["DB_USER"] = "test"
os.environ["DB_PASSWORD"] = "test"
os.environ["DB_PORT"] = "5432"
os.environ["DB_NAME"] = "test"

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from user_backend.__main__ import app
from user_backend.models.base import Base
import importlib
user_module = importlib.import_module("user_backend.routers.user")


@pytest.fixture
def client(monkeypatch, tmp_path):
    database_path = tmp_path / "test.db"
    engine = create_engine(
        f"sqlite:///{database_path}",
        connect_args={"check_same_thread": False},
    )

    testing_session = sessionmaker(
        autocommit=False,
        autoflush=False,
        bind=engine,
    )

    Base.metadata.create_all(bind=engine)

    class TestDatabase:
        def __enter__(self):
            self.session = testing_session()
            return self.session

        def __exit__(self, exc_type, exc_val, exc_tb):
            self.session.close()

    monkeypatch.setattr(user_module, "Database", TestDatabase)

    with TestClient(app) as test_client:
        yield test_client

    Base.metadata.drop_all(bind=engine)
    engine.dispose()


def test_get_users_empty(client):
    response = client.get("/api/v1/users/")
    assert response.status_code == 200
    assert response.json() == []


def test_create_and_get_user(client):
    response = client.post(
        "/api/v1/users/",
        json={"name": "Test", "age": 20, "male": True},
    )
    assert response.status_code == 200

    user_id = response.json()
    response = client.get(f"/api/v1/users/{user_id}")

    assert response.status_code == 200
    assert response.json()["name"] == "Test"


def test_get_missing_user(client):
    response = client.get("/api/v1/users/999999")
    assert response.status_code == 404


def test_update_user(client):
    created = client.post(
        "/api/v1/users/",
        json={"name": "Old", "age": 20, "male": True},
    )
    user_id = created.json()

    response = client.put(
        f"/api/v1/users/{user_id}",
        json={"name": "New"},
    )
    assert response.status_code == 204

    updated = client.get(f"/api/v1/users/{user_id}")
    assert updated.json()["name"] == "New"


def test_delete_user(client):
    created = client.post(
        "/api/v1/users/",
        json={"name": "Delete", "age": 20, "male": True},
    )
    user_id = created.json()

    response = client.delete(
        "/api/v1/users",
        params={"user_id": user_id},
    )
    assert response.status_code == 204

    deleted = client.get(f"/api/v1/users/{user_id}")
    assert deleted.status_code == 404
