from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)


def test_home():
    response = client.get("/")

    assert response.status_code == 200
    assert response.json()["message"] == "AI Sales Backend is running 🚀"


def test_login():
    response = client.post(
        "/login",
        data={
            "username": "newuser@gmail.com",
            "password": "1234"
        }
    )

    assert response.status_code == 200

    data = response.json()

    assert "access_token" in data
    assert data["token_type"] == "bearer"