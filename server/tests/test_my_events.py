"""US 132 – רשימת האירועים שלי."""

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


def _add_event(fake_database, name: str, organizer_id: str, status="active"):
    """יוצר אירוע ישירות בבסיס הנתונים המדומה."""

    return fake_database.table("events").insert({
        "name": name,
        "description": f"תיאור של {name}",
        "organizer_id": organizer_id,
        "status": status
    }).execute().data[0]


def _invite(fake_database, event_id, user_id, status="pending"):
    """יוצר הזמנה לאירוע."""

    fake_database.table("event_invitations").insert({
        "event_id": event_id,
        "user_id": user_id,
        "status": status
    }).execute()


@pytest.fixture
def organizer(client):
    return _register(client, "טליה חליוה", "talya@example.com")


@pytest.fixture
def invitee(client):
    return _register(client, "יעל ברק", "yael@example.com")


def test_empty_list_when_there_are_no_events(client, organizer):
    """קריטריון 7: מצב ריק כשאין אירועים."""

    response = client.get("/api/me/events", headers=organizer["headers"])

    assert response.status_code == 200
    assert response.json() == []


def test_organized_events_are_listed(client, fake_database, organizer):
    """קריטריון 1: אירועים שאני מארגנת מופיעים ומסומנים ככאלה."""

    _add_event(fake_database, "ערב בישול", organizer["id"])

    response = client.get("/api/me/events", headers=organizer["headers"])

    assert response.status_code == 200

    events = response.json()

    assert len(events) == 1
    assert events[0]["name"] == "ערב בישול"
    assert events[0]["is_organizer"] is True


def test_accepted_invitation_is_listed(
    client,
    fake_database,
    organizer,
    invitee
):
    """קריטריונים 2 ו-3: אירוע שאישרתי אליו הזמנה מופיע כמשתתפת."""

    event = _add_event(fake_database, "טיול בגליל", organizer["id"])
    _invite(fake_database, event["id"], invitee["id"], status="accepted")

    response = client.get("/api/me/events", headers=invitee["headers"])

    events = response.json()

    assert len(events) == 1
    assert events[0]["name"] == "טיול בגליל"
    assert events[0]["is_organizer"] is False


def test_pending_invitation_is_not_listed(
    client,
    fake_database,
    organizer,
    invitee
):
    """קריטריון 4: הזמנה שטרם אושרה אינה מופיעה ברשימה."""

    event = _add_event(fake_database, "ערב משחקים", organizer["id"])
    _invite(fake_database, event["id"], invitee["id"], status="pending")

    response = client.get("/api/me/events", headers=invitee["headers"])

    assert response.json() == []


def test_event_of_another_user_is_not_listed(
    client,
    fake_database,
    organizer,
    invitee
):
    """קריטריון 5: אירוע שאין לי גישה אליו אינו מופיע."""

    _add_event(fake_database, "אירוע פרטי", organizer["id"])

    response = client.get("/api/me/events", headers=invitee["headers"])

    assert response.json() == []


def test_cancelled_event_is_hidden_from_the_invitee(
    client,
    fake_database,
    organizer,
    invitee
):
    """קריטריון 6: אירוע מבוטל מוסתר ממוזמנת."""

    event = _add_event(
        fake_database,
        "מפגש שבוטל",
        organizer["id"],
        status="cancelled"
    )
    _invite(fake_database, event["id"], invitee["id"], status="accepted")

    response = client.get("/api/me/events", headers=invitee["headers"])

    assert response.json() == []


def test_cancelled_event_stays_with_the_organizer(
    client,
    fake_database,
    organizer
):
    """קריטריון 6: המארגנת ממשיכה לראות את האירוע שביטלה."""

    _add_event(
        fake_database,
        "מפגש שבוטל",
        organizer["id"],
        status="cancelled"
    )

    response = client.get("/api/me/events", headers=organizer["headers"])

    events = response.json()

    assert len(events) == 1
    assert events[0]["status"] == "cancelled"


def test_my_events_requires_authentication(client):
    """דרישת אבטחה: הרשימה פתוחה למשתמשת מחוברת בלבד."""

    response = client.get("/api/me/events")

    assert response.status_code == 401


# ---------------------------------------------------------------------------
# US 136 – כרטיס אירוע
# ---------------------------------------------------------------------------

def test_card_shows_organizer_and_invitee_count(
    client,
    fake_database,
    organizer,
    invitee
):
    """קריטריונים 2–4 ו-9: שם, תיאור, מארגנת ומספר מוזמנות."""

    event = _add_event(fake_database, "ערב קולינרי", organizer["id"])
    _invite(fake_database, event["id"], invitee["id"], status="accepted")

    card = client.get(
        "/api/me/events",
        headers=organizer["headers"]
    ).json()[0]

    assert card["name"] == "ערב קולינרי"
    assert card["description"] == "תיאור של ערב קולינרי"
    assert card["organizer_name"] == "טליה חליוה"
    assert card["invitee_count"] == 1


def test_card_shows_groups_when_the_event_belongs_to_groups(
    client,
    fake_database,
    organizer
):
    """קריטריון 3: אירוע קבוצתי מציג את שמות הקבוצות."""

    event = _add_event(fake_database, "מפגש קבוצה", organizer["id"])

    group = fake_database.table("groups").insert({
        "name": "חברות מהתואר",
        "owner_id": organizer["id"]
    }).execute().data[0]

    fake_database.table("event_groups").insert({
        "event_id": event["id"],
        "group_id": group["id"]
    }).execute()

    card = client.get(
        "/api/me/events",
        headers=organizer["headers"]
    ).json()[0]

    assert card["group_names"] == ["חברות מהתואר"]


def test_card_hides_details_that_were_not_set(
    client,
    fake_database,
    organizer
):
    """קריטריון 8: פרטים שלא נקבעו אינם מוצגים."""

    _add_event(fake_database, "אירוע ללא פרטים", organizer["id"])

    card = client.get(
        "/api/me/events",
        headers=organizer["headers"]
    ).json()[0]

    assert card["group_names"] == []
    assert card["scheduled_at"] is None
    assert card["location"] is None
    assert card["poll_status"] is None


def test_card_shows_date_and_location_when_they_are_set(
    client,
    fake_database,
    organizer
):
    """קריטריונים 5 ו-7: מועד סופי ומיקום מוצגים ברגע שנקבעו."""

    fake_database.table("events").insert({
        "name": "פיקניק",
        "description": "פיקניק בפארק",
        "organizer_id": organizer["id"],
        "status": "active",
        "date_mode": "fixed",
        "fixed_datetime": "2027-01-10T18:00:00+02:00",
        "location": "פארק הירקון"
    }).execute()

    card = client.get(
        "/api/me/events",
        headers=organizer["headers"]
    ).json()[0]

    assert card["scheduled_at"].startswith("2027-01-10")
    assert card["location"] == "פארק הירקון"


def test_card_shows_the_poll_while_it_is_open(
    client,
    fake_database,
    organizer
):
    """קריטריון 6: כשיש סקר מועדים פתוח, מצב הסקר מוצג ואין עדיין מועד."""

    fake_database.table("events").insert({
        "name": "ערב משחקים",
        "description": "בוחרות מועד",
        "organizer_id": organizer["id"],
        "status": "active",
        "date_mode": "poll",
        "poll_deadline": "2027-01-01T12:00:00+02:00",
        "fixed_datetime": "2027-01-10T18:00:00+02:00"
    }).execute()

    card = client.get(
        "/api/me/events",
        headers=organizer["headers"]
    ).json()[0]

    assert card["scheduled_at"] is None
    assert card["poll_status"] == "פתוח להצבעה"


def test_card_shows_the_date_once_the_poll_is_closed(
    client,
    fake_database,
    organizer
):
    """קריטריון 5: משנסגר הסקר, המועד שנבחר הוא המועד הסופי של האירוע."""

    fake_database.table("events").insert({
        "name": "ערב משחקים",
        "description": "המועד נבחר",
        "organizer_id": organizer["id"],
        "status": "active",
        "date_mode": "poll",
        "poll_closed_at": "2026-12-01T10:00:00+02:00",
        "fixed_datetime": "2027-01-10T18:00:00+02:00"
    }).execute()

    card = client.get(
        "/api/me/events",
        headers=organizer["headers"]
    ).json()[0]

    assert card["scheduled_at"].startswith("2027-01-10")
    assert card["poll_status"] is None


def test_card_hides_a_location_that_was_not_decided(
    client,
    fake_database,
    organizer
):
    """קריטריון 8: מיקום שסומן כטרם נקבע אינו מוצג על הכרטיס."""

    fake_database.table("events").insert({
        "name": "מפגש",
        "description": "המיקום טרם נקבע",
        "organizer_id": organizer["id"],
        "status": "active",
        "location": "ייקבע בהמשך",
        "location_tbd": True
    }).execute()

    card = client.get(
        "/api/me/events",
        headers=organizer["headers"]
    ).json()[0]

    assert card["location"] is None


def test_card_shows_the_cost_when_it_was_set(
    client,
    fake_database,
    organizer
):
    """קריטריון 10: עלות האירוע מוצגת גם כשפעילות התשלומים כבויה."""

    fake_database.table("events").insert({
        "name": "סדנת בישול",
        "description": "סדנה בתשלום",
        "organizer_id": organizer["id"],
        "status": "active",
        "cost": "80 ש\"ח"
    }).execute()

    card = client.get(
        "/api/me/events",
        headers=organizer["headers"]
    ).json()[0]

    assert card["cost"] == "80 ש\"ח"
