"""בדיקות למחיקת אירוע (US 117)."""

import re
from pathlib import Path

import pytest

import database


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

    for row in database.get_client().tables["events"].rows:
        row["status"] = "cancelled"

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
