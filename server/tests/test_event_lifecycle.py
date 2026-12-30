"""בדיקות לביטול אירוע (US 116) ולמחיקת אירוע (US 117)."""

import re
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

import invitation_repository
from errors import DatabaseError


SCHEMA = Path(__file__).parents[2] / "database" / "schema.sql"


def _register(client, full_name, email):
    """רושמת משתמשת ומחזירה את כותרת ההרשאה שלה."""

    response = client.post(
        "/api/register",
        json={
            "full_name": full_name,
            "username": email.split("@")[0],
            "password": "Password123",
            "email": email,
            "salutation": "female"
        }
    )

    assert response.status_code == 201

    return {"Authorization": f"Bearer {response.json()['access_token']}"}


def _invite(client, headers, event_id, email):
    response = client.post(
        f"/api/events/{event_id}/invitations",
        json={"email": email},
        headers=headers
    )

    assert response.status_code == 201


def _accept(client, headers, event_id):
    response = client.post(f"/api/events/{event_id}/accept", headers=headers)

    assert response.status_code == 200


def _get(client, headers, event_id):
    return client.get(f"/api/events/{event_id}", headers=headers)


def _my_event_ids(client, headers):
    response = client.get("/api/me/events", headers=headers)

    return [event["id"] for event in response.json()]


def _cancelled_messages(client, headers):
    """הודעות הביטול במרכז ההתראות של המשתמשת."""

    response = client.get("/api/notifications", headers=headers)

    return [
        notification["message"]
        for notification in response.json()["notifications"]
        if notification["type"] == "event_cancelled"
    ]


def _cancel(client, headers, event_id):
    return client.post(f"/api/events/{event_id}/cancel", headers=headers)


def _delete(client, headers, event_id):
    return client.delete(f"/api/events/{event_id}", headers=headers)


@pytest.fixture
def guest_headers(client):
    """מוזמנת שתאשר את ההזמנה."""

    return _register(client, "יעל ברק", "yael@example.com")


@pytest.fixture
def pending_headers(client):
    """מוזמנת שלא תאשר את ההזמנה."""

    return _register(client, "הילה ברנד", "hila@example.com")


@pytest.fixture
def event_id(client, auth_headers, guest_headers, pending_headers):
    """אירוע של auth_headers, עם מוזמנת אחת שאישרה ואחת שעוד לא."""

    response = client.post(
        "/api/events",
        json={"name": "פיקניק בפארק", "description": "מביאים שמיכות"},
        headers=auth_headers
    )
    new_id = response.json()["id"]

    _invite(client, auth_headers, new_id, "yael@example.com")
    _accept(client, guest_headers, new_id)
    _invite(client, auth_headers, new_id, "hila@example.com")

    return new_id


# ---------------------------------------------------------------------------
# US 116 – ביטול אירוע
# ---------------------------------------------------------------------------

def test_us116_ac2_ac3_organizer_still_sees_the_cancelled_event(
    client, auth_headers, event_id
):
    """קריטריונים 2 ו-3: המצב "מבוטל", והמארגנת עדיין רואה את האירוע."""

    response = _cancel(client, auth_headers, event_id)

    assert response.status_code == 200
    assert response.json()["status"] == "cancelled"
    assert _get(client, auth_headers, event_id).json()["status"] == "cancelled"
    assert _my_event_ids(client, auth_headers) == [event_id]


def test_us116_ac4_ac6_invitees_lose_the_event(
    client, auth_headers, guest_headers, pending_headers, event_id
):
    """קריטריונים 4 ו-6: האירוע נעלם גם למי שאישרה וגם למי שעוד לא."""

    _cancel(client, auth_headers, event_id)

    assert _get(client, guest_headers, event_id).status_code == 404
    assert _my_event_ids(client, guest_headers) == []
    assert client.get(
        "/api/invitations/mine", headers=pending_headers
    ).json() == []


def test_us116_ac5_every_invitee_gets_one_notification(
    client, auth_headers, guest_headers, pending_headers, event_id
):
    """קריטריון 5: התראה אחת לכל מוזמנת, גם למי שלא אישרה, ולא למארגנת."""

    _cancel(client, auth_headers, event_id)

    for headers in (guest_headers, pending_headers):
        messages = _cancelled_messages(client, headers)

        assert len(messages) == 1
        assert "פיקניק בפארק" in messages[0]

    assert _cancelled_messages(client, auth_headers) == []


def test_us116_ac1_only_organizer_can_cancel(
    client, auth_headers, guest_headers, event_id
):
    """קריטריון 1: מוזמנת שאישרה מקבלת 403, והאירוע נשאר פעיל."""

    assert _cancel(client, guest_headers, event_id).status_code == 403
    assert _get(client, auth_headers, event_id).json()["status"] == "active"


def test_us116_ac7_cancelled_event_cannot_be_edited(
    client, auth_headers, event_id
):
    """קריטריון 7: אחרי הביטול גם המארגנת לא עורכת."""

    _cancel(client, auth_headers, event_id)

    response = client.patch(
        f"/api/events/{event_id}", json={"name": "שם אחר"}, headers=auth_headers
    )

    assert response.status_code == 409


def test_us116_ac8_cancelling_twice_is_rejected(
    client, auth_headers, guest_headers, event_id
):
    """קריטריון 8: הביטול סופי. ביטול חוזר נדחה ולא שולח התראה נוספת."""

    _cancel(client, auth_headers, event_id)

    assert _cancel(client, auth_headers, event_id).status_code == 409
    assert len(_cancelled_messages(client, guest_headers)) == 1


def test_us116_ac5_event_stays_active_when_invitees_cannot_be_loaded(
    client, auth_headers, event_id, monkeypatch
):
    """קריטריון 5: לא מבטלים בלי לדעת למי להודיע. אפשר לנסות שוב."""

    def fail(_event_id):
        raise DatabaseError("list_by_event failed")

    monkeypatch.setattr(invitation_repository, "list_by_event", fail)

    assert _cancel(client, auth_headers, event_id).status_code == 500
    assert _get(client, auth_headers, event_id).json()["status"] == "active"


def test_us116_ac5_failed_notification_does_not_fail_the_cancel(
    client, auth_headers, fake_database, event_id, monkeypatch
):
    """קריטריון 5: האירוע כבר בוטל, ולכן לא מחזירים שגיאה למארגנת."""

    def fail(_values):
        raise RuntimeError("insert failed")

    monkeypatch.setattr(
        fake_database.table("notifications"), "insert", fail
    )

    response = _cancel(client, auth_headers, event_id)

    assert response.status_code == 200
    assert response.json()["status"] == "cancelled"


def test_us116_cancelled_event_creates_no_reminder(client, auth_headers):
    """חיבור ל-US 168: רק האירוע שלא בוטל מייצר תזכורת."""

    soon = datetime.now(timezone.utc) + timedelta(hours=12)

    kept, cancelled = [
        client.post(
            "/api/events",
            json={
                "name": name,
                "description": "נפגשות בפארק",
                "fixed_datetime": soon.isoformat()
            },
            headers=auth_headers
        ).json()["id"]
        for name in ("פיקניק", "סרט")
    ]
    _cancel(client, auth_headers, cancelled)

    response = client.get("/api/notifications", headers=auth_headers)

    assert [
        notification["target_id"]
        for notification in response.json()["notifications"]
        if notification["type"] == "event_reminder"
    ] == [kept]


def test_us116_cancel_requires_authentication(client, event_id):
    """דרישת אבטחה: בלי טוקן מקבלים 401."""

    assert client.post(f"/api/events/{event_id}/cancel").status_code == 401


# ---------------------------------------------------------------------------
# US 117 – מחיקת אירוע
# ---------------------------------------------------------------------------

def test_us117_ac2_ac4_deleted_event_is_gone_for_everyone(
    client, auth_headers, guest_headers, pending_headers, event_id
):
    """קריטריונים 2 ו-4: מוחקים גם אחרי הזמנות, והאירוע לא זמין לאף אחת."""

    response = _delete(client, auth_headers, event_id)

    assert response.status_code == 204

    for headers in (auth_headers, guest_headers):
        assert _get(client, headers, event_id).status_code == 404
        assert _my_event_ids(client, headers) == []

    assert client.get(
        "/api/invitations/mine", headers=pending_headers
    ).json() == []


def test_us117_ac1_only_organizer_can_delete(
    client, auth_headers, guest_headers, pending_headers, event_id
):
    """קריטריון 1: מוזמנות מקבלות 403, גם מי שאישרה, והאירוע נשאר."""

    assert _delete(client, guest_headers, event_id).status_code == 403
    assert _delete(client, pending_headers, event_id).status_code == 403
    assert _get(client, auth_headers, event_id).status_code == 200


def test_us117_ac3_cancelled_event_can_be_deleted(
    client, auth_headers, event_id
):
    """קריטריון 3 (וקריטריון 9 של US 116): אפשר למחוק גם אירוע שבוטל."""

    _cancel(client, auth_headers, event_id)

    assert _delete(client, auth_headers, event_id).status_code == 204
    assert _my_event_ids(client, auth_headers) == []


def test_us117_delete_twice_returns_404(client, auth_headers, event_id):
    """מקרה קצה: אירוע שכבר נמחק."""

    _delete(client, auth_headers, event_id)

    assert _delete(client, auth_headers, event_id).status_code == 404


def test_us117_delete_requires_authentication(client, event_id):
    """דרישת אבטחה: בלי טוקן מקבלים 401."""

    assert client.delete(f"/api/events/{event_id}").status_code == 401


def test_us117_ac2_no_table_blocks_deleting_an_event():
    """קריטריון 2: כל הפניה לטבלאות האירוע חייבת להגדיר מה קורה במחיקה.

    בלי on delete cascade (או set null) Postgres מסרב למחוק את האירוע,
    והבסיס המזויף של הבדיקות לא היה מגלה את זה.
    """

    if not SCHEMA.exists():
        pytest.skip("schema.sql is not available inside the server container")

    # גם הפניות לטבלאות שנמחקות עם האירוע, כמו event_invitations
    sql = re.sub(r"--.*", "", SCHEMA.read_text(encoding="utf-8"))
    references = re.findall(
        r"references\s+(?:public\.)?(events|event_\w+)\s*(?:\([^)]*\))?"
        r"(\s*on\s+delete\s+(?:cascade|set\s+null))?",
        sql,
        re.IGNORECASE
    )

    assert references
    assert [table for table, action in references if not action] == []
