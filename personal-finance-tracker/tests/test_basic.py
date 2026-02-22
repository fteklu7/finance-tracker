import os
import tempfile
import pytest

from app import create_app


@pytest.fixture()
def client():
    db_fd, db_path = tempfile.mkstemp()
    os.environ["DB_PATH"] = db_path
    os.environ["SECRET_KEY"] = "test-secret"

    app = create_app()
    app.config.update({"TESTING": True})

    with app.test_client() as client:
        yield client

    os.close(db_fd)
    os.unlink(db_path)


def test_register_and_login_flow(client):
    r = client.post("/register", data={"username": "jeff", "password": "password123"}, follow_redirects=True)
    assert r.status_code == 200

    r = client.post("/login", data={"username": "jeff", "password": "password123"}, follow_redirects=True)
    assert r.status_code == 200
    assert b"Dashboard" in r.data


def test_requires_login(client):
    r = client.get("/dashboard", follow_redirects=False)
    assert r.status_code in (301, 302)
