"""US 179 / Task 267 – בדיקות לשמירת הצבעות בסקר תאריכים ושימורן בעריכה."""

from datetime import datetime, timezone

import pytest

import event_repository


FUTURE_DEADLINE = "2030-01-01T10:00:00Z"
OPTION_1 = "2030-01-02T10:00:00Z"
OPTION_2 = "2030-01-03T10:00:00Z"
OPTION_3 = "2030-01-04T10:00:00Z"
OPTION_4 = "2030-01-05T10:00:00Z"


def _register(client, full_name, email):
    """רושמת משתמשת ומחזירה את כותרת ההרשאה שלה."""

    response = client.post(
        "/api/register",
        json={
            "full_name": full_name,
            "username": email.split("@")[0],
            "password": "Password123",
            "email": email,
            "salutation": "female",
        },
    )

    assert response.status_code == 201

    return {"Authorization": f"Bearer {response.json()['access_token']}"}


def _user_id(client, headers):
    """מחזירה את מזהה המשתמשת לפי הטוקן שלה."""

    return client.get("/api/users/me", headers=headers).json()["id"]


@pytest.fixture
def other_headers(client):
    """כותרת ההרשאה של משתמשת שנייה."""

    return _register(client, "יעל ברק", "yael@example.com")


@pytest.fixture
def third_headers(client):
    """כותרת ההרשאה של משתמשת שלישית."""

    return _register(client, "דנה כהן", "dana@example.com")


def _create_poll(
    client,
    headers,
    options=None,
    deadline=FUTURE_DEADLINE,
    **overrides,
):
    """יוצרת אירוע עם סקר תאריכים תקין ומחזירה את התשובה."""

    body = {
        "name": "ארוחת ערב",
        "description": "נבחר מועד שמתאים לכולן",
        "date_mode": "poll",
        "poll_deadline": deadline,
        "date_options": options if options is not None else [OPTION_1, OPTION_2, OPTION_3],
    }
    body.update(overrides)

    response = client.post("/api/events", json=body, headers=headers)
    assert response.status_code == 201
    return response.json()


def _create_fixed(client, headers, **overrides):
    """יוצרת אירוע עם תאריך קבוע."""

    body = {
        "name": "מפגש קבוע",
        "description": "בלי סקר",
        "date_mode": "fixed",
        "fixed_datetime": OPTION_1,
    }
    body.update(overrides)

    response = client.post("/api/events", json=body, headers=headers)
    assert response.status_code == 201
    return response.json()


def _add_invitation(fake_database, event_id, user_id, invited_by, status="accepted"):
    """מוסיפה הזמנה לאירוע ישירות בבסיס הנתונים המזויף."""

    fake_database.table("event_invitations").insert(
        {
            "event_id": event_id,
            "user_id": user_id,
            "invited_by": invited_by,
            "status": status,
        }
    ).execute()


def _set_event_fields(fake_database, event_id, **fields):
    """מעדכנת שדות באירוע ישירות בבסיס הנתונים המזויף."""

    for row in fake_database.tables["events"].rows:
        if row["id"] == event_id:
            row.update(fields)
            return
    raise AssertionError(f"event {event_id} not found in fake database")


# ---------------------------------------------------------------------------
# שליפת מועדים והצבעה תקינה
# ---------------------------------------------------------------------------

def test_us179_create_and_get_poll_returns_poll_options_with_ids(client, auth_headers):
    """יצירה ושליפה של סקר מחזירות poll_options עם מזהים, ספירת אפס ו-date_options."""

    created = _create_poll(client, auth_headers)

    assert created["poll_closed_at"] is None
    assert len(created["date_options"]) == 3
    assert len(created["poll_options"]) == 3
    assert len({opt["id"] for opt in created["poll_options"]}) == 3
    assert all(opt["vote_count"] == 0 for opt in created["poll_options"])
    assert all(opt["selected_by_me"] is False for opt in created["poll_options"])

    fetched = client.get(f"/api/events/{created['id']}", headers=auth_headers)
    assert fetched.status_code == 200
    assert fetched.json()["poll_options"] == created["poll_options"]


def test_us179_organizer_can_vote_multiple_options(client, auth_headers):
    """המארגנת יכולה לסמן כמה מועדים במקביל והם נשמרים בשליפה חוזרת."""

    event = _create_poll(client, auth_headers)
    opt1, opt2, opt3 = [opt["id"] for opt in event["poll_options"]]

    vote_res = client.put(
        f"/api/events/{event['id']}/votes",
        headers=auth_headers,
        json={"option_ids": [opt1, opt2]},
    )

    assert vote_res.status_code == 200
    body = vote_res.json()
    assert body["event_id"] == event["id"]
    assert body["selected_option_ids"] == [opt1, opt2]
    assert [opt["vote_count"] for opt in body["poll_options"]] == [1, 1, 0]
    assert [opt["selected_by_me"] for opt in body["poll_options"]] == [True, True, False]

    fetched = client.get(f"/api/events/{event['id']}", headers=auth_headers).json()
    assert [opt["vote_count"] for opt in fetched["poll_options"]] == [1, 1, 0]
    assert [opt["selected_by_me"] for opt in fetched["poll_options"]] == [True, True, False]


def test_us179_accepted_invitee_votes_accumulate_per_user(
    client, auth_headers, other_headers, fake_database
):
    """הצבעות של המארגנת ושל מוזמנת שאישרה נצברות יחד, ו-selected_by_me אישי לכל אחת."""

    event = _create_poll(client, auth_headers)
    opt1, opt2, opt3 = [opt["id"] for opt in event["poll_options"]]
    organizer_id = _user_id(client, auth_headers)
    invitee_id = _user_id(client, other_headers)
    _add_invitation(fake_database, event["id"], invitee_id, organizer_id, status="accepted")

    assert client.put(
        f"/api/events/{event['id']}/votes",
        headers=auth_headers,
        json={"option_ids": [opt1, opt2]},
    ).status_code == 200

    invitee_res = client.put(
        f"/api/events/{event['id']}/votes",
        headers=other_headers,
        json={"option_ids": [opt2, opt3]},
    )

    assert invitee_res.status_code == 200
    invitee_body = invitee_res.json()
    assert [opt["vote_count"] for opt in invitee_body["poll_options"]] == [1, 2, 1]
    assert [opt["selected_by_me"] for opt in invitee_body["poll_options"]] == [False, True, True]

    organizer_view = client.get(f"/api/events/{event['id']}", headers=auth_headers).json()
    assert [opt["vote_count"] for opt in organizer_view["poll_options"]] == [1, 2, 1]
    assert [opt["selected_by_me"] for opt in organizer_view["poll_options"]] == [True, True, False]


def test_us179_user_can_change_and_clear_votes(client, auth_headers):
    """אפשר לשנות בחירה למועדים אחרים, ושליחת רשימה ריקה מסירה את כל ההצבעות שלי."""

    event = _create_poll(client, auth_headers)
    opt1, opt2, opt3 = [opt["id"] for opt in event["poll_options"]]

    client.put(
        f"/api/events/{event['id']}/votes",
        headers=auth_headers,
        json={"option_ids": [opt1, opt2]},
    )

    updated = client.put(
        f"/api/events/{event['id']}/votes",
        headers=auth_headers,
        json={"option_ids": [opt3]},
    ).json()
    assert updated["selected_option_ids"] == [opt3]
    assert [opt["vote_count"] for opt in updated["poll_options"]] == [0, 0, 1]

    cleared = client.put(
        f"/api/events/{event['id']}/votes",
        headers=auth_headers,
        json={"option_ids": []},
    ).json()
    assert cleared["selected_option_ids"] == []
    assert [opt["vote_count"] for opt in cleared["poll_options"]] == [0, 0, 0]


def test_us179_duplicate_option_ids_counted_once(
    client, auth_headers, fake_database
):
    """אותו מזהה מועד פעמיים נשמר ונספר פעם אחת בלבד."""

    event = _create_poll(client, auth_headers)
    opt1 = event["poll_options"][0]["id"]

    res = client.put(
        f"/api/events/{event['id']}/votes",
        headers=auth_headers,
        json={"option_ids": [opt1, opt1]},
    )

    assert res.status_code == 200
    assert res.json()["poll_options"][0]["vote_count"] == 1
    assert len(fake_database.tables["event_date_votes"].rows) == 1


# ---------------------------------------------------------------------------
# אבטחה, הרשאות וחסימות (401 / 404 / 409 / 422)
# ---------------------------------------------------------------------------

def test_us179_vote_requires_authentication(client, auth_headers):
    """דרישת אבטחה: הצבעה דורשת התחברות (401)."""

    event = _create_poll(client, auth_headers)
    opt1 = event["poll_options"][0]["id"]

    res = client.put(
        f"/api/events/{event['id']}/votes",
        json={"option_ids": [opt1]},
    )

    assert res.status_code == 401


def test_us179_uninvited_and_pending_users_cannot_vote(
    client, auth_headers, other_headers, third_headers, fake_database
):
    """משתמשת לא מוזמנת או עם הזמנה ממתינה לא מקבלות גישה להצבעה (404)."""

    event = _create_poll(client, auth_headers)
    opt1 = event["poll_options"][0]["id"]
    organizer_id = _user_id(client, auth_headers)
    pending_id = _user_id(client, third_headers)
    _add_invitation(fake_database, event["id"], pending_id, organizer_id, status="pending")

    res_uninvited = client.put(
        f"/api/events/{event['id']}/votes",
        headers=other_headers,
        json={"option_ids": [opt1]},
    )
    res_pending = client.put(
        f"/api/events/{event['id']}/votes",
        headers=third_headers,
        json={"option_ids": [opt1]},
    )

    assert res_uninvited.status_code == 404
    assert res_pending.status_code == 404


def test_us179_cannot_vote_on_fixed_event_returns_409(client, auth_headers):
    """אירוע עם תאריך קבוע מחזיר 409 בניסיון להצביע."""

    event = _create_fixed(client, auth_headers)

    res = client.put(
        f"/api/events/{event['id']}/votes",
        headers=auth_headers,
        json={"option_ids": []},
    )

    assert res.status_code == 409


def test_us179_cannot_vote_on_cancelled_event_returns_409(
    client, auth_headers, fake_database
):
    """אירוע מבוטל מחזיר 409 בניסיון להצביע."""

    event = _create_poll(client, auth_headers)
    opt1 = event["poll_options"][0]["id"]
    _set_event_fields(fake_database, event["id"], status="cancelled")

    res = client.put(
        f"/api/events/{event['id']}/votes",
        headers=auth_headers,
        json={"option_ids": [opt1]},
    )

    assert res.status_code == 409


def test_us179_cannot_vote_after_deadline_returns_409(
    client, auth_headers, fake_database
):
    """לאחר שהדד-ליין של הסקר עבר אי אפשר לשמור הצבעה (409)."""

    event = _create_poll(client, auth_headers)
    opt1 = event["poll_options"][0]["id"]
    _set_event_fields(
        fake_database, event["id"], poll_deadline="2020-01-01T10:00:00+00:00"
    )

    res = client.put(
        f"/api/events/{event['id']}/votes",
        headers=auth_headers,
        json={"option_ids": [opt1]},
    )

    assert res.status_code == 409


def test_us179_cannot_vote_when_poll_closed_returns_409(
    client, auth_headers, fake_database
):
    """לאחר סגירת הסקר (poll_closed_at) אי אפשר לשנות הצבעה (409)."""

    event = _create_poll(client, auth_headers)
    opt1 = event["poll_options"][0]["id"]
    closed_at = "2026-12-01T10:00:00+00:00"
    _set_event_fields(fake_database, event["id"], poll_closed_at=closed_at)

    fetched = client.get(f"/api/events/{event['id']}", headers=auth_headers).json()
    assert fetched["poll_closed_at"] == closed_at

    res = client.put(
        f"/api/events/{event['id']}/votes",
        headers=auth_headers,
        json={"option_ids": [opt1]},
    )

    assert res.status_code == 409


def test_us179_rejects_unknown_or_other_event_option_id_without_losing_votes(
    client, auth_headers
):
    """מזהה מועד לא קיים או מאירוע אחר נדחה ב-422 בלי למחוק את ההצבעה הקיימת."""

    event_a = _create_poll(client, auth_headers)
    event_b = _create_poll(client, auth_headers, name="אירוע אחר")
    opt_a1 = event_a["poll_options"][0]["id"]
    opt_b1 = event_b["poll_options"][0]["id"]

    client.put(
        f"/api/events/{event_a['id']}/votes",
        headers=auth_headers,
        json={"option_ids": [opt_a1]},
    )

    res_unknown = client.put(
        f"/api/events/{event_a['id']}/votes",
        headers=auth_headers,
        json={"option_ids": ["00000000-0000-0000-0000-000000000000"]},
    )
    res_other = client.put(
        f"/api/events/{event_a['id']}/votes",
        headers=auth_headers,
        json={"option_ids": [opt_b1]},
    )

    assert res_unknown.status_code == 422
    assert res_other.status_code == 422

    fetched = client.get(f"/api/events/{event_a['id']}", headers=auth_headers).json()
    assert fetched["poll_options"][0]["vote_count"] == 1
    assert fetched["poll_options"][0]["selected_by_me"] is True


# ---------------------------------------------------------------------------
# שימור הצבעות בעריכת האירוע ותאימות פורמטים
# ---------------------------------------------------------------------------

def test_us179_editing_poll_options_preserves_votes_for_unchanged_options(
    client, auth_headers
):
    """עריכת רשימת המועדים שומרת את ה-id ואת ההצבעות של מועד שלא השתנה (גם בפורמט ISO אחר)."""

    event = _create_poll(client, auth_headers, options=[OPTION_1, OPTION_2])
    opt1_id = event["poll_options"][0]["id"]

    assert client.put(
        f"/api/events/{event['id']}/votes",
        headers=auth_headers,
        json={"option_ids": [opt1_id]},
    ).status_code == 200

    patch_res = client.patch(
        f"/api/events/{event['id']}",
        headers=auth_headers,
        json={
            "date_mode": "poll",
            "poll_deadline": FUTURE_DEADLINE,
            "date_options": [
                "2030-01-02T10:00:00+00:00",
                OPTION_4,
            ],
        },
    )

    assert patch_res.status_code == 200
    options_by_id = {opt["id"]: opt for opt in patch_res.json()["poll_options"]}
    assert len(options_by_id) == 2
    assert opt1_id in options_by_id
    assert options_by_id[opt1_id]["vote_count"] == 1
    assert options_by_id[opt1_id]["selected_by_me"] is True

    new_opts = [opt for oid, opt in options_by_id.items() if oid != opt1_id]
    assert len(new_opts) == 1
    assert new_opts[0]["vote_count"] == 0


def test_us179_parse_iso_datetime_handles_supabase_formats():
    """מפרש מחרוזות ISO עם Z, קיזוז קצר (+02) ו-5 ספרות שבר לאותו UTC."""

    utc_z = event_repository.parse_iso_datetime("2030-01-01T10:00:00Z")
    short_offset = event_repository.parse_iso_datetime("2030-01-01T12:00:00+02")
    five_digits = event_repository.parse_iso_datetime("2030-01-01T10:00:00.12345+00:00")

    assert utc_z == datetime(2030, 1, 1, 10, 0, 0, tzinfo=timezone.utc)
    assert short_offset == utc_z
    assert five_digits == datetime(2030, 1, 1, 10, 0, 0, 123450, tzinfo=timezone.utc)