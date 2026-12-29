"""בדיקות להוספת מועד לסקר ולקביעת המועד הסופי (US 182)."""

from datetime import datetime, timedelta, timezone

import pytest

import event_repository


DEADLINE = "2030-01-01T10:00:00Z"
OPTION_1 = "2030-01-02T10:00:00Z"
OPTION_2 = "2030-01-03T10:00:00Z"
NEW_OPTION = "2030-01-04T10:00:00Z"


def _create_event(client, headers, **overrides):
    body = {
        "name": "ארוחת ערב",
        "description": "נבחר מועד שמתאים לכולן",
        "date_mode": "poll",
        "poll_deadline": DEADLINE,
        "date_options": [OPTION_1, OPTION_2]
    }
    body.update(overrides)

    response = client.post("/api/events", json=body, headers=headers)

    assert response.status_code == 201

    return response.json()


def _get(client, headers, event):
    return client.get(f"/api/events/{event['id']}", headers=headers).json()


def _vote(client, headers, event, *option_ids):
    return client.put(
        f"/api/events/{event['id']}/votes",
        json={"option_ids": list(option_ids)},
        headers=headers
    )


def _add_option(client, headers, event, option_datetime=NEW_OPTION):
    return client.post(
        f"/api/events/{event['id']}/date-options",
        json={"option_datetime": option_datetime},
        headers=headers
    )


def _set_final_date(client, headers, event, option_id):
    return client.post(
        f"/api/events/{event['id']}/final-date",
        json={"option_id": option_id},
        headers=headers
    )


@pytest.fixture
def guest_headers(client):
    """משתמשת שתוזמן לאירוע ותאשר."""

    response = client.post(
        "/api/register",
        json={
            "full_name": "יעל ברק",
            "username": "yael",
            "password": "Password123",
            "email": "yael@example.com",
            "salutation": "female"
        }
    )

    return {"Authorization": f"Bearer {response.json()['access_token']}"}


@pytest.fixture
def poll(client, auth_headers, guest_headers):
    """אירוע של auth_headers עם סקר פתוח, שהמוזמנת הצביעה בו למועד הראשון."""

    event = _create_event(client, auth_headers)

    client.post(
        f"/api/events/{event['id']}/invitations",
        json={"email": "yael@example.com"},
        headers=auth_headers
    )
    client.post(f"/api/events/{event['id']}/accept", headers=guest_headers)
    vote = _vote(client, guest_headers, event, event["poll_options"][0]["id"])

    assert vote.status_code == 200

    return event


# ---------------------------------------------------------------------------
# קביעת המועד הסופי
# ---------------------------------------------------------------------------

def test_us182_ac2_final_date_updates_the_event_and_closes_the_poll(
    client, auth_headers, guest_headers, poll
):
    """קריטריון 2: תאריך האירוע מתעדכן והסקר נסגר, וכולן רואות את זה."""

    chosen = poll["poll_options"][1]

    response = _set_final_date(client, auth_headers, poll, chosen["id"])

    assert response.status_code == 200

    for event in (
        response.json(),
        _get(client, auth_headers, poll),
        _get(client, guest_headers, poll)
    ):
        assert event["fixed_datetime"] == chosen["option_datetime"]
        assert event["poll_closed_at"] is not None
        # תוצאות הסקר נשארות גלויות
        assert [o["vote_count"] for o in event["poll_options"]] == [1, 0]


def test_us182_final_date_can_be_set_after_the_voting_deadline(
    client, auth_headers, fake_database, poll
):
    """מקרה קצה: בדרך כלל בוחרים מועד רק אחרי שההצבעה הסתיימה."""

    for row in fake_database.tables["events"].rows:
        row["poll_deadline"] = "2020-01-01T10:00:00Z"

    response = _set_final_date(
        client, auth_headers, poll, poll["poll_options"][0]["id"]
    )

    assert response.status_code == 200
    assert response.json()["poll_closed_at"] is not None


def test_us182_ac3_votes_are_locked_after_closing(
    client, auth_headers, guest_headers, poll
):
    """קריטריון 3: אחרי הסגירה אי אפשר לשנות הצבעה."""

    first, second = (option["id"] for option in poll["poll_options"])
    _set_final_date(client, auth_headers, poll, first)

    assert _vote(client, guest_headers, poll, second).status_code == 409
    assert [
        option["vote_count"]
        for option in _get(client, auth_headers, poll)["poll_options"]
    ] == [1, 0]


def test_us182_ac3_only_organizer_manages_the_poll(
    client, auth_headers, guest_headers, poll
):
    """קריטריון 3: משתתפת מקבלת 403 בשתי הפעולות, והסקר נשאר פתוח."""

    option_id = poll["poll_options"][0]["id"]

    assert _set_final_date(
        client, guest_headers, poll, option_id
    ).status_code == 403
    assert _add_option(client, guest_headers, poll).status_code == 403

    event = _get(client, auth_headers, poll)

    assert event["poll_closed_at"] is None
    assert len(event["poll_options"]) == 2


def test_us182_ac3_final_date_cannot_be_replaced(client, auth_headers, poll):
    """קריטריון 3: המועד נעול, ובחירה נוספת נדחית."""

    first, second = poll["poll_options"]
    _set_final_date(client, auth_headers, poll, first["id"])

    assert _set_final_date(
        client, auth_headers, poll, second["id"]
    ).status_code == 409
    assert _get(client, auth_headers, poll)["fixed_datetime"] == (
        first["option_datetime"]
    )


def test_us182_ac3_of_two_parallel_requests_only_the_first_wins(poll):
    """קריטריון 3: שתיהן ראו סקר פתוח, והתנאי שבעדכון עוצר את השנייה."""

    first, second = (
        event_repository.close_poll(poll["id"], option["option_datetime"])
        for option in poll["poll_options"]
    )

    assert first["poll_closed_at"] is not None
    assert second is None


def test_us182_past_option_cannot_be_the_final_date(client, auth_headers):
    """מקרה קצה: הבחירה סופית, ולכן מועד שעבר נדחה והסקר נשאר פתוח."""

    event = _create_event(
        client, auth_headers, date_options=["2020-01-02T10:00:00Z", OPTION_1]
    )

    response = _set_final_date(
        client, auth_headers, event, event["poll_options"][0]["id"]
    )

    assert response.status_code == 422
    assert _get(client, auth_headers, event)["poll_closed_at"] is None


def test_us182_removing_an_invitee_keeps_the_final_date(
    client, auth_headers, guest_headers, poll
):
    """חיבור ל-US 127: גם בסקר סגור ההצבעה שלה נמחקת, והמועד לא משתנה."""

    chosen = poll["poll_options"][0]
    guest_id = client.get("/api/users/me", headers=guest_headers).json()["id"]
    _set_final_date(client, auth_headers, poll, chosen["id"])

    response = client.delete(
        f"/api/events/{poll['id']}/invitations/{guest_id}",
        headers=auth_headers
    )
    event = _get(client, auth_headers, poll)

    assert response.status_code == 204
    assert event["poll_options"][0]["vote_count"] == 0
    assert event["fixed_datetime"] == chosen["option_datetime"]


@pytest.mark.parametrize("change", [
    {"date_mode": "fixed"},
    {"fixed_datetime": NEW_OPTION},
    {"poll_deadline": "2030-01-05T10:00:00Z"},
    {"date_options": [OPTION_1, NEW_OPTION]}
])
def test_us182_ac3_dates_are_locked_in_event_editing_too(
    client, auth_headers, poll, change
):
    """קריטריון 3: גם עריכת האירוע לא משנה מועדים אחרי הסגירה."""

    chosen = poll["poll_options"][0]
    _set_final_date(client, auth_headers, poll, chosen["id"])

    response = client.patch(
        f"/api/events/{poll['id']}", json=change, headers=auth_headers
    )
    event = _get(client, auth_headers, poll)

    assert response.status_code == 409
    assert event["fixed_datetime"] == chosen["option_datetime"]
    assert len(event["poll_options"]) == 2


def test_us182_name_can_still_be_edited_after_closing(
    client, auth_headers, poll
):
    """מקרה קצה: רק המועדים נעולים. את השם והתיאור עדיין אפשר לערוך."""

    chosen = poll["poll_options"][0]
    _set_final_date(client, auth_headers, poll, chosen["id"])

    response = client.patch(
        f"/api/events/{poll['id']}",
        json={"name": "ארוחת צהריים"},
        headers=auth_headers
    )

    assert response.status_code == 200
    assert response.json()["name"] == "ארוחת צהריים"
    assert response.json()["fixed_datetime"] == chosen["option_datetime"]


def test_us182_option_of_another_event_is_rejected(client, auth_headers, poll):
    """מקרה קצה: בוחרים רק מתוך המועדים של הסקר הזה."""

    other = _create_event(client, auth_headers)

    response = _set_final_date(
        client, auth_headers, poll, other["poll_options"][0]["id"]
    )

    assert response.status_code == 422
    assert _get(client, auth_headers, poll)["poll_closed_at"] is None


def test_us182_final_date_triggers_the_event_reminder(client, auth_headers):
    """חיבור ל-US 168: מועד סופי ב-24 השעות הקרובות מייצר תזכורת."""

    now = datetime.now(timezone.utc)
    event = _create_event(
        client,
        auth_headers,
        poll_deadline=(now + timedelta(hours=1)).isoformat(),
        date_options=[
            (now + timedelta(hours=3)).isoformat(),
            (now + timedelta(days=5)).isoformat()
        ]
    )

    def reminders():
        response = client.get("/api/notifications", headers=auth_headers)

        return [
            notification["target_id"]
            for notification in response.json()["notifications"]
            if notification["type"] == "event_reminder"
        ]

    assert reminders() == []

    _set_final_date(client, auth_headers, event, event["poll_options"][0]["id"])

    assert reminders() == [event["id"]]


# ---------------------------------------------------------------------------
# הוספת מועד לסקר פתוח
# ---------------------------------------------------------------------------

def test_us182_ac1_organizer_adds_an_option_and_votes_are_kept(
    client, auth_headers, guest_headers, poll
):
    """קריטריון 1: המועד נוסף, ההצבעות נשארות, ואפשר להצביע לו."""

    response = _add_option(client, auth_headers, poll)

    assert response.status_code == 201

    options = response.json()["poll_options"]

    assert [option["vote_count"] for option in options] == [1, 0, 0]
    assert _vote(
        client, guest_headers, poll, options[2]["id"]
    ).status_code == 200


@pytest.mark.parametrize("option_datetime, expected", [
    # אותו רגע כמו OPTION_1, כתוב באזור זמן אחר
    ("2030-01-02T12:00:00+02:00", 409),
    ("2020-01-01T10:00:00Z", 422),
    # בלי אזור זמן אי אפשר לדעת לאיזה רגע הכוונה
    ("2030-01-04T10:00:00", 422),
    ("not-a-date", 422)
])
def test_us182_invalid_option_is_rejected(
    client, auth_headers, poll, option_datetime, expected
):
    """מקרי קצה: מועד שכבר קיים, שעבר, או שאינו תקין."""

    assert _add_option(
        client, auth_headers, poll, option_datetime
    ).status_code == expected
    assert len(_get(client, auth_headers, poll)["poll_options"]) == 2


def test_us182_poll_has_at_most_20_options(client, auth_headers):
    """מקרה קצה: אותה מגבלה כמו ביצירת האירוע ובהצבעה."""

    event = _create_event(
        client,
        auth_headers,
        date_options=[f"2030-02-{day:02d}T10:00:00Z" for day in range(1, 21)]
    )

    assert _add_option(client, auth_headers, event).status_code == 409


# ---------------------------------------------------------------------------
# מתי שתי הפעולות חסומות
# ---------------------------------------------------------------------------

def test_us182_closed_poll_gets_no_new_options(client, auth_headers, poll):
    """מקרה קצה: אחרי הסגירה לא מוסיפים מועדים."""

    _set_final_date(client, auth_headers, poll, poll["poll_options"][0]["id"])

    assert _add_option(client, auth_headers, poll).status_code == 409


def test_us182_event_with_a_fixed_date_has_no_poll(client, auth_headers):
    """מקרה קצה: אירוע שנוצר עם תאריך קבוע."""

    event = _create_event(
        client, auth_headers, date_mode="fixed", fixed_datetime=OPTION_1
    )

    assert _add_option(client, auth_headers, event).status_code == 409
    assert _set_final_date(
        client, auth_headers, event, "any"
    ).status_code == 409


def test_us182_cancelled_event_is_locked(client, auth_headers, poll):
    """מקרה קצה: אירוע מבוטל."""

    client.post(f"/api/events/{poll['id']}/cancel", headers=auth_headers)

    assert _add_option(client, auth_headers, poll).status_code == 409
    assert _set_final_date(
        client, auth_headers, poll, poll["poll_options"][0]["id"]
    ).status_code == 409


def test_us182_requires_authentication(client, poll):
    """דרישת אבטחה: בלי טוקן מקבלים 401."""

    option_id = poll["poll_options"][0]["id"]

    assert _add_option(client, None, poll).status_code == 401
    assert _set_final_date(client, None, poll, option_id).status_code == 401
