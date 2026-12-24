"""בדיקות לסיפור משתמש 94 / Task 228 – ניהול בקשות חברות נכנסות."""

import uuid

import pytest


SEND_URL = "/api/friends/requests"
RECEIVED_URL = "/api/friends/requests/received"
FRIENDS_URL = "/api/friends"


def _register(client, full_name, username, email):
    response = client.post(
        "/api/register",
        json={
            "full_name": full_name,
            "username": username,
            "email": email,
            "password": "Password123",
            "salutation": "female"
        }
    )

    assert response.status_code == 201

    body = response.json()

    return {
        "id": body["user"]["id"],
        "headers": {"Authorization": f"Bearer {body['access_token']}"}
    }


@pytest.fixture
def sender(client):
    """המשתמשת ששולחת את הבקשה."""

    return _register(client, "יעל ברק", "yael", "yael@example.com")


@pytest.fixture
def receiver(client):
    """המשתמשת שמקבלת את הבקשה."""

    return _register(client, "נועה כהן", "noa", "noa@example.com")


@pytest.fixture
def request_id(client, sender, receiver):
    """בקשה ממתינה מהשולחת אל המקבלת."""

    response = client.post(
        SEND_URL,
        json={"receiver_id": receiver["id"]},
        headers=sender["headers"]
    )

    assert response.status_code == 201

    return response.json()["id"]


def _respond(client, request_id, action, user):
    return client.post(
        f"/api/friends/requests/{request_id}/{action}",
        headers=user["headers"]
    )


# ---------------------------------------------------------------------------
# קריטריונים 1 ו-2 – רשימת הבקשות שהתקבלו ופרטי השולחת
# ---------------------------------------------------------------------------

def test_received_list_shows_pending_request_with_sender(
    client, sender, receiver, request_id
):
    response = client.get(RECEIVED_URL, headers=receiver["headers"])

    assert response.status_code == 200

    body = response.json()

    assert len(body) == 1
    assert body[0]["id"] == request_id
    assert body[0]["status"] == "pending"
    assert body[0]["sender"] == {
        "id": str(sender["id"]),
        "full_name": "יעל ברק",
        "username": "yael",
        "email": "yael@example.com"
    }


def test_received_list_excludes_requests_i_sent(client, sender, request_id):
    response = client.get(RECEIVED_URL, headers=sender["headers"])

    assert response.json() == []


def test_received_list_requires_authentication(client):
    assert client.get(RECEIVED_URL).status_code == 401


# ---------------------------------------------------------------------------
# קריטריונים 3 ו-5 – אישור, והשולחת נכנסת לרשימת החברים
# ---------------------------------------------------------------------------

def test_accept_adds_both_users_to_friends(
    client, sender, receiver, request_id
):
    response = _respond(client, request_id, "accept", receiver)

    assert response.status_code == 200
    assert response.json()["status"] == "accepted"

    receiver_friends = client.get(FRIENDS_URL, headers=receiver["headers"])
    sender_friends = client.get(FRIENDS_URL, headers=sender["headers"])

    assert [f["id"] for f in receiver_friends.json()] == [str(sender["id"])]
    assert receiver_friends.json()[0]["full_name"] == "יעל ברק"
    assert [f["id"] for f in sender_friends.json()] == [str(receiver["id"])]

    # הבקשה כבר לא ממתינה
    assert client.get(RECEIVED_URL, headers=receiver["headers"]).json() == []


def test_friends_list_is_empty_before_accepting(
    client, receiver, request_id
):
    assert client.get(FRIENDS_URL, headers=receiver["headers"]).json() == []


# ---------------------------------------------------------------------------
# קריטריונים 4 ו-6 – דחייה, והבקשה יוצאת מרשימת הממתינות
# ---------------------------------------------------------------------------

def test_reject_removes_request_from_pending_list(
    client, sender, receiver, request_id
):
    response = _respond(client, request_id, "reject", receiver)

    assert response.status_code == 200
    assert response.json()["status"] == "rejected"

    assert client.get(RECEIVED_URL, headers=receiver["headers"]).json() == []
    assert client.get(FRIENDS_URL, headers=receiver["headers"]).json() == []
    assert client.get(FRIENDS_URL, headers=sender["headers"]).json() == []


# ---------------------------------------------------------------------------
# הרשאות ומקרי קצה
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("action", ["accept", "reject"])
def test_sender_cannot_respond_to_own_request(
    client, sender, request_id, action
):
    assert _respond(client, request_id, action, sender).status_code == 404


@pytest.mark.parametrize("action", ["accept", "reject"])
def test_other_user_cannot_respond(client, request_id, action):
    stranger = _register(client, "דנה לוי", "dana", "dana@example.com")

    assert _respond(client, request_id, action, stranger).status_code == 404


@pytest.mark.parametrize("first, second", [
    ("accept", "reject"),
    ("reject", "accept"),
    ("accept", "accept"),
])
def test_request_cannot_be_answered_twice(
    client, receiver, request_id, first, second
):
    assert _respond(client, request_id, first, receiver).status_code == 200
    assert _respond(client, request_id, second, receiver).status_code == 409


def test_unknown_request_is_not_found(client, receiver):
    response = _respond(client, uuid.uuid4(), "accept", receiver)

    assert response.status_code == 404


def test_invalid_request_id_is_rejected(client, receiver):
    assert _respond(client, "not-a-uuid", "accept", receiver).status_code == 422


@pytest.mark.parametrize("action", ["accept", "reject"])
def test_responding_requires_authentication(client, request_id, action):
    response = client.post(f"/api/friends/requests/{request_id}/{action}")

    assert response.status_code == 401


def test_friends_list_requires_authentication(client):
    assert client.get(FRIENDS_URL).status_code == 401
