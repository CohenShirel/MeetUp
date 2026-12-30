"""US 169 – סימון התראה אחת כנקראה בלחיצה עליה."""

import pytest


def _register(client, full_name: str, email: str) -> dict:
    """יוצר משתמשת ומחזיר את מזהה המשתמשת ואת כותרת ההרשאה שלה."""

    response = client.post(
        "/api/register",
        json={
            "full_name": full_name,
            "username": email.split("@")[0],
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


def _add_notification(fake_database, user_id: str, kind="event_invitation"):
    """יוצר התראה שלא נקראה ישירות בבסיס הנתונים המדומה."""

    return fake_database.table("notifications").insert({
        "user_id": user_id,
        "type": kind,
        "message": "הוזמנת לאירוע",
        "target_id": "7",
        "is_read": False,
        "created_at": "2026-12-01T10:00:00+02:00"
    }).execute().data[0]


@pytest.fixture
def talya(client):
    return _register(client, "טליה חליוה", "talya@example.com")


@pytest.fixture
def yael(client):
    return _register(client, "יעל ברק", "yael@example.com")


def test_ac1_clicking_a_notification_marks_it_as_read(
    client,
    fake_database,
    talya
):
    """קריטריון 1: ההתראה מסומנת כנקראה."""

    notification = _add_notification(fake_database, talya["id"])

    response = client.post(
        f"/api/notifications/{notification['id']}/read",
        headers=talya["headers"]
    )

    assert response.status_code == 200

    listed = client.get(
        "/api/notifications", headers=talya["headers"]
    ).json()["notifications"]

    assert listed[0]["is_read"] is True


def test_ac1_the_unread_counter_goes_down_by_one(
    client,
    fake_database,
    talya
):
    """קריטריון 1: מונה ההתראות שלא נקראו קטן באחת."""

    first = _add_notification(fake_database, talya["id"])
    _add_notification(fake_database, talya["id"], kind="friend_request")

    before = client.get(
        "/api/notifications", headers=talya["headers"]
    ).json()["unread_count"]

    response = client.post(
        f"/api/notifications/{first['id']}/read",
        headers=talya["headers"]
    )

    assert before == 2
    assert response.json()["unread_count"] == before - 1


def test_reading_the_same_notification_twice_does_not_change_the_counter(
    client,
    fake_database,
    talya
):
    """לחיצה חוזרת על אותה התראה אינה מקטינה את המונה שוב."""

    notification = _add_notification(fake_database, talya["id"])
    path = f"/api/notifications/{notification['id']}/read"

    client.post(path, headers=talya["headers"])
    response = client.post(path, headers=talya["headers"])

    assert response.status_code == 200
    assert response.json()["unread_count"] == 0


def test_a_notification_of_another_user_is_not_found(
    client,
    fake_database,
    talya,
    yael
):
    """התראה של משתמשת אחרת אינה ניתנת לסימון, ומוחזר 404."""

    notification = _add_notification(fake_database, yael["id"])

    response = client.post(
        f"/api/notifications/{notification['id']}/read",
        headers=talya["headers"]
    )

    assert response.status_code == 404

    listed = client.get(
        "/api/notifications", headers=yael["headers"]
    ).json()["notifications"]

    assert listed[0]["is_read"] is False


def test_an_unknown_notification_is_not_found(client, talya):
    """מזהה שאינו קיים מחזיר 404."""

    response = client.post(
        "/api/notifications/999999/read",
        headers=talya["headers"]
    )

    assert response.status_code == 404


def test_marking_a_notification_requires_authentication(
    client,
    fake_database,
    talya
):
    """בלי טוקן אי אפשר לסמן התראה."""

    notification = _add_notification(fake_database, talya["id"])

    response = client.post(f"/api/notifications/{notification['id']}/read")

    assert response.status_code in (401, 403)
