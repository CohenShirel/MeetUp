"""US 135 – סדר האירועים ברשימת "האירועים שלי"."""

import pytest


def _register(client, full_name: str, email: str) -> dict:
    """יוצר משתמשת ומחזיר את פרטיה ואת הטוקן שלה."""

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


def _add_event(fake_database, organizer_id: str, name: str, **details):
    """יוצר אירוע ישירות בבסיס הנתונים המדומה."""

    row = {
        "name": name,
        "description": f"תיאור של {name}",
        "organizer_id": organizer_id,
        "status": "active"
    }
    row.update(details)

    fake_database.table("events").insert(row).execute()


@pytest.fixture
def organizer(client):
    return _register(client, "טליה חליוה", "talya@example.com")


def _names(client, organizer) -> list:
    """שמות האירועים לפי הסדר שבו השרת מחזיר אותם."""

    response = client.get("/api/me/events", headers=organizer["headers"])

    assert response.status_code == 200

    return [card["name"] for card in response.json()]


def test_ac1_ac2_dated_events_are_ordered_from_the_closest(
    client,
    fake_database,
    organizer
):
    """קריטריונים 1 ו-2: אירועים עם מועד סופי מסודרים מהקרוב לרחוק."""

    _add_event(
        fake_database,
        organizer["id"],
        "רחוק",
        date_mode="fixed",
        fixed_datetime="2027-05-01T18:00:00+02:00"
    )
    _add_event(
        fake_database,
        organizer["id"],
        "קרוב",
        date_mode="fixed",
        fixed_datetime="2027-01-01T18:00:00+02:00"
    )
    _add_event(
        fake_database,
        organizer["id"],
        "אמצע",
        date_mode="fixed",
        fixed_datetime="2027-03-01T18:00:00+02:00"
    )

    assert _names(client, organizer) == ["קרוב", "אמצע", "רחוק"]


def test_ac3_events_without_a_date_come_last(
    client,
    fake_database,
    organizer
):
    """קריטריון 3: אירועים שטרם נקבע להם מועד סופי מופיעים בסוף הרשימה."""

    _add_event(fake_database, organizer["id"], "בלי מועד")
    _add_event(
        fake_database,
        organizer["id"],
        "עם מועד",
        date_mode="fixed",
        fixed_datetime="2027-01-01T18:00:00+02:00"
    )

    assert _names(client, organizer) == ["עם מועד", "בלי מועד"]


def test_ac4_an_open_poll_counts_as_an_event_without_a_date(
    client,
    fake_database,
    organizer
):
    """קריטריון 4: אירוע בשלב סקר שטרם נסגר נחשב ללא מועד סופי."""

    _add_event(
        fake_database,
        organizer["id"],
        "בסקר",
        date_mode="poll",
        poll_deadline="2027-01-01T12:00:00+02:00",
        fixed_datetime="2027-01-02T18:00:00+02:00"
    )
    _add_event(
        fake_database,
        organizer["id"],
        "נקבע",
        date_mode="fixed",
        fixed_datetime="2027-04-01T18:00:00+02:00"
    )

    assert _names(client, organizer) == ["נקבע", "בסקר"]


def test_ac5_closing_the_poll_moves_the_event_into_place(
    client,
    fake_database,
    organizer
):
    """קריטריון 5: משנקבע מועד סופי, מיקום האירוע ברשימה מתעדכן."""

    _add_event(
        fake_database,
        organizer["id"],
        "נסגר הסקר",
        date_mode="poll",
        poll_closed_at="2026-12-01T10:00:00+02:00",
        fixed_datetime="2027-01-01T18:00:00+02:00"
    )
    _add_event(
        fake_database,
        organizer["id"],
        "מאוחר יותר",
        date_mode="fixed",
        fixed_datetime="2027-02-01T18:00:00+02:00"
    )

    assert _names(client, organizer) == ["נסגר הסקר", "מאוחר יותר"]
