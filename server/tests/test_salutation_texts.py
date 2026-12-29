"""US 91 קריטריון 3 – הודעות השרת מנוסחות בלשון הפנייה שנבחרה."""

import pytest


def _register(client, email: str, user_salutation: str) -> dict:
    """יוצר משתמש עם לשון הפנייה המבוקשת ומחזיר את כותרת ההרשאה שלו."""

    response = client.post(
        "/api/register",
        json={
            "full_name": "דני כהן" if user_salutation == "male" else "טליה חליוה",
            "username": email.split("@")[0],
            "email": email,
            "password": "Password123",
            "salutation": user_salutation
        }
    )

    assert response.status_code == 201

    body = response.json()

    return {
        "email": email,
        "headers": {"Authorization": f"Bearer {body['access_token']}"}
    }


def _create_event(client, headers, group_ids=None) -> dict:
    """יוצר אירוע, עם או בלי שיוך לקבוצות."""

    return client.post(
        "/api/events",
        json={
            "name": "מפגש",
            "description": "מפגש לדוגמה",
            "group_ids": group_ids or []
        },
        headers=headers
    )


@pytest.mark.parametrize(
    "user_salutation, expected",
    [("female", "שאת חברה בהן"), ("male", "שאתה חבר בהן")]
)
def test_group_message_follows_the_salutation(
    client,
    fake_database,
    user_salutation,
    expected
):
    """שיוך אירוע לקבוצה שאינה שלי: ההודעה בלשון הפנייה שנבחרה."""

    user = _register(client, f"{user_salutation}1@example.com", user_salutation)

    response = _create_event(client, user["headers"], group_ids=["999"])

    assert response.status_code == 403
    assert expected in response.json()["detail"]


@pytest.mark.parametrize(
    "user_salutation, expected",
    [("female", "את המארגנת"), ("male", "אתה המארגן")]
)
def test_self_invitation_message_follows_the_salutation(
    client,
    fake_database,
    user_salutation,
    expected
):
    """הזמנה עצמית של המארגנת: ההודעה בלשון הפנייה שנבחרה."""

    user = _register(client, f"{user_salutation}2@example.com", user_salutation)
    event_id = _create_event(client, user["headers"]).json()["id"]

    response = client.post(
        f"/api/events/{event_id}/invitations",
        json={"email": user["email"]},
        headers=user["headers"]
    )

    assert response.status_code == 422
    assert expected in response.json()["detail"]
