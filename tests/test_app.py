import pytest
from fastapi.testclient import TestClient

import src.app as app_module


@pytest.fixture
def client(monkeypatch):
    test_activities = {
        "Chess Club": {
            "description": "Play chess",
            "schedule": "Fridays",
            "max_participants": 2,
            "participants": ["existing@example.edu"],
        },
        "Full Club": {
            "description": "A full activity",
            "schedule": "Mondays",
            "max_participants": 1,
            "participants": ["existing@example.edu"],
        },
    }
    monkeypatch.setattr(app_module, "activities", test_activities)

    with TestClient(app_module.app) as test_client:
        yield test_client


def test_root_redirects_to_static_index(client):
    response = client.get("/", follow_redirects=False)

    assert response.status_code == 307
    assert response.headers["location"] == "/static/index.html"


def test_get_activities_returns_activity_data(client):
    response = client.get("/activities")

    assert response.status_code == 200
    assert response.json()["Chess Club"]["participants"] == ["existing@example.edu"]


def test_signup_adds_participant(client):
    response = client.post(
        "/activities/Chess Club/signup",
        params={"email": "new@example.edu"},
    )

    assert response.status_code == 200
    assert response.json() == {"message": "Signed up new@example.edu for Chess Club"}
    assert "new@example.edu" in client.get("/activities").json()["Chess Club"]["participants"]


@pytest.mark.parametrize(
    ("activity", "params", "status_code", "detail"),
    [
        ("Unknown Club", {"email": "new@example.edu"}, 404, "Activity not found"),
        ("Chess Club", {"email": "existing@example.edu"}, 400,
         "Student already signed up for this activity"),
        ("Full Club", {"email": "new@example.edu"}, 400, "Activity is full"),
        ("Chess Club", {"email": ""}, 400, "Email is required"),
    ],
)
def test_signup_rejects_invalid_requests(client, activity, params, status_code, detail):
    response = client.post(f"/activities/{activity}/signup", params=params)

    assert response.status_code == status_code
    assert response.json()["detail"] == detail


def test_signup_requires_email(client):
    response = client.post("/activities/Chess Club/signup")

    assert response.status_code == 422


def test_unregister_removes_participant(client):
    response = client.delete(
        "/activities/Chess Club/participants",
        params={"email": "existing@example.edu"},
    )

    assert response.status_code == 200
    assert response.json() == {
        "message": "Unregistered existing@example.edu from Chess Club"
    }
    assert client.get("/activities").json()["Chess Club"]["participants"] == []


@pytest.mark.parametrize(
    ("activity", "params", "status_code", "detail"),
    [
        ("Unknown Club", {"email": "existing@example.edu"}, 404, "Activity not found"),
        ("Chess Club", {"email": "missing@example.edu"}, 404,
         "Student is not signed up for this activity"),
        ("Chess Club", {"email": ""}, 400, "Email is required"),
    ],
)
def test_unregister_rejects_invalid_requests(client, activity, params, status_code, detail):
    response = client.delete(
        f"/activities/{activity}/participants",
        params=params,
    )

    assert response.status_code == status_code
    assert response.json()["detail"] == detail


def test_unregister_requires_email(client):
    response = client.delete("/activities/Chess Club/participants")

    assert response.status_code == 422
