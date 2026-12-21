"""בדיקות לסיפור משתמש 93 / Task 226 – שליחת בקשת חברות."""

import pytest


URL = "/api/friends/requests"


@pytest.fixture
def other_user(client):
    """משתמשת רשומה נוספת, שאליה נשלחת הבקשה."""

    response = client.post(
        "/api/register",
        json={
            "full_name": "יעל ברק",
            "username": "yael",
            "email": "yael@example.com",
            "password": "Password123",
            "salutation": "female"
        }
    )

    assert response.status_code == 201

    return response.json()


def test_send_request_saves_pending_friendship(
    client, fake_database, registered_user, auth_headers, other_user
):
    """בקשה תקינה נשמרת בסטטוס ממתין, והשולחת נלקחת מהטוקן."""

    response = client.post(
        URL,
        json={"receiver_id": other_user["user"]["id"]},
        headers=auth_headers
    )

    assert response.status_code == 201

    rows = fake_database.table("friendships").rows

    assert len(rows) == 1
    assert rows[0]["sender_id"] == int(registered_user["user"]["id"])
    assert rows[0]["receiver_id"] == int(other_user["user"]["id"])
    assert rows[0]["status"] == "pending"


def test_cannot_send_request_to_self(
    client, fake_database, registered_user, auth_headers
):
    """לא ניתן לשלוח בקשת חברות לעצמי."""

    response = client.post(
        URL,
        json={"receiver_id": registered_user["user"]["id"]},
        headers=auth_headers
    )

    assert response.status_code == 400
    assert fake_database.table("friendships").rows == []


def test_unknown_receiver_is_rejected(client, auth_headers):
    """בקשה למשתמשת שאינה קיימת נדחית."""

    response = client.post(
        URL,
        json={"receiver_id": 999999},
        headers=auth_headers
    )

    assert response.status_code == 404


def test_invalid_receiver_id_is_rejected(client, auth_headers):
    """מזהה שאינו מספר נדחה."""

    response = client.post(
        URL,
        json={"receiver_id": "not-a-number"},
        headers=auth_headers
    )

    assert response.status_code == 422


def test_duplicate_request_is_rejected(
    client, fake_database, auth_headers, other_user
):
    """לא ניתן לשלוח את אותה בקשה פעמיים."""

    body = {"receiver_id": other_user["user"]["id"]}

    assert client.post(URL, json=body, headers=auth_headers).status_code == 201
    assert client.post(URL, json=body, headers=auth_headers).status_code == 409
    assert len(fake_database.table("friendships").rows) == 1


def test_reverse_request_is_rejected(
    client, fake_database, registered_user, auth_headers, other_user
):
    """אם קיימת בקשה ממני אליה, היא לא יכולה לשלוח בקשה נגדית."""

    client.post(
        URL,
        json={"receiver_id": other_user["user"]["id"]},
        headers=auth_headers
    )

    response = client.post(
        URL,
        json={"receiver_id": registered_user["user"]["id"]},
        headers={"Authorization": f"Bearer {other_user['access_token']}"}
    )

    assert response.status_code == 409
    assert len(fake_database.table("friendships").rows) == 1


@pytest.mark.parametrize("code, expected", [("23505", 409), ("XX000", 500)])
def test_database_errors_on_insert(
    client, fake_database, auth_headers, other_user, monkeypatch,
    code, expected
):
    """הפרת ייחודיות בבקשות מקבילות מחזירה 409, ותקלה אחרת מחזירה 500."""

    class InsertError(Exception):
        pass

    def failing_insert(values):
        error = InsertError("insert failed")
        error.code = code
        raise error

    monkeypatch.setattr(
        fake_database.table("friendships"), "insert", failing_insert
    )

    response = client.post(
        URL,
        json={"receiver_id": other_user["user"]["id"]},
        headers=auth_headers
    )

    assert response.status_code == expected


def test_send_request_requires_authentication(client, other_user):
    """דרישת אבטחה: רק משתמשת מחוברת יכולה לשלוח בקשה."""

    response = client.post(
        URL,
        json={"receiver_id": other_user["user"]["id"]}
    )

    assert response.status_code == 401
