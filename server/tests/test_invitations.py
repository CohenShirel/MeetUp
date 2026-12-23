"""בדיקות להזמנות לאירוע: US 121 (הזמנה), US 125 (אישור) ו-US 126 (גישה)."""

import pytest

import database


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


def _user_id(client, headers):
    return client.get("/api/users/me", headers=headers).json()["id"]


def _create_event(client, headers, **overrides):
    body = {"name": "פיקניק בפארק", "description": "מביאים שמיכות ואוכל"}
    body.update(overrides)

    response = client.post("/api/events", json=body, headers=headers)

    assert response.status_code == 201

    return response.json()["id"]


def _invite(client, headers, event_id, email):
    return client.post(
        f"/api/events/{event_id}/invitations",
        json={"email": email},
        headers=headers
    )


def _cancel_directly(event_id):
    """מסמנת אירוע כמבוטל ישירות ב-DB המזויף (הביטול עצמו הוא US 116)."""

    for row in database.get_client().tables["events"].rows:
        if row["id"] == event_id:
            row["status"] = "cancelled"


@pytest.fixture
def guest_headers(client):
    """משתמשת רשומה שתוזמן לאירוע."""

    return _register(client, "יעל ברק", "yael@example.com")


@pytest.fixture
def stranger_headers(client):
    """משתמשת רשומה שאין לה שום קשר לאירוע."""

    return _register(client, "הילה ברנד", "hila@example.com")


@pytest.fixture
def event_id(client, auth_headers):
    """אירוע שהמשתמשת הראשית (auth_headers) מארגנת."""

    return _create_event(client, auth_headers)


# ---------------------------------------------------------------------------
# US 121 – הזמנת משתמשות רשומות לאירוע
# ---------------------------------------------------------------------------

def test_us121_ac1_organizer_can_invite_registered_user(
    client, auth_headers, guest_headers, event_id
):
    """קריטריון 1: המארגנת מזמינה משתמשת רשומה לפי המייל שלה."""

    response = _invite(client, auth_headers, event_id, "yael@example.com")

    assert response.status_code == 201
    assert response.json()["email"] == "yael@example.com"
    assert response.json()["full_name"] == "יעל ברק"
    assert response.json()["status"] == "pending"


def test_us121_ac1_email_is_case_insensitive(
    client, auth_headers, guest_headers, event_id
):
    """מקרה קצה: אותיות גדולות ורווחים במייל לא משנים."""

    response = _invite(client, auth_headers, event_id, "  YAEL@example.com ")

    assert response.status_code == 201


def test_us121_ac1_unregistered_email_is_rejected(
    client, auth_headers, event_id
):
    """קריטריון 1: אפשר להזמין רק משתמשים רשומים."""

    response = _invite(client, auth_headers, event_id, "nobody@example.com")

    assert response.status_code == 404
    assert "רשומה" in response.json()["detail"]


def test_us121_invalid_email_is_rejected(client, auth_headers, event_id):
    """מקרה קצה: מייל לא תקין נדחה בוולידציה."""

    response = _invite(client, auth_headers, event_id, "not-an-email")

    assert response.status_code == 422


def test_us121_ac2_can_invite_user_outside_event_groups(
    client, auth_headers, guest_headers
):
    """קריטריון 2: אפשר להזמין גם מי שלא חברה באף קבוצה של האירוע."""

    me = _user_id(client, auth_headers)
    fake = database.get_client()
    group = fake.table("groups").insert(
        {"name": "חוג קריאה", "owner_id": me}
    ).execute().data[0]
    fake.table("group_members").insert(
        {"group_id": group["id"], "user_id": me, "role": "admin"}
    )
    event_id = _create_event(client, auth_headers, group_ids=[group["id"]])

    response = _invite(client, auth_headers, event_id, "yael@example.com")

    assert response.status_code == 201


def test_us121_ac3_invited_users_appear_in_invitee_list(
    client, auth_headers, guest_headers, stranger_headers, event_id
):
    """קריטריון 3: המוזמנות מתווספות לרשימת המוזמנים של האירוע."""

    _invite(client, auth_headers, event_id, "yael@example.com")
    _invite(client, auth_headers, event_id, "hila@example.com")

    response = client.get(
        f"/api/events/{event_id}/invitations", headers=auth_headers
    )

    assert response.status_code == 200
    assert {row["email"] for row in response.json()} == {
        "yael@example.com",
        "hila@example.com",
    }
    assert {row["status"] for row in response.json()} == {"pending"}


def test_us121_ac3_same_user_cannot_be_invited_twice(
    client, auth_headers, guest_headers, event_id
):
    """מקרה קצה: כפילות. אותה משתמשת לא מוזמנת פעמיים."""

    _invite(client, auth_headers, event_id, "yael@example.com")

    response = _invite(client, auth_headers, event_id, "yael@example.com")

    assert response.status_code == 409

    invitees = client.get(
        f"/api/events/{event_id}/invitations", headers=auth_headers
    ).json()

    assert len(invitees) == 1


def test_us121_ac3_concurrent_duplicate_returns_409(
    client, auth_headers, guest_headers, event_id, monkeypatch
):
    """מקרה קצה: שתי הזמנות במקביל. ה-unique ב-DB חוסם, והתשובה 409 ולא 500."""

    import invitation_repository

    def raise_duplicate(**_kwargs):
        raise invitation_repository.DuplicateInvitationError("duplicate")

    monkeypatch.setattr(
        invitation_repository, "create_invitation", raise_duplicate
    )

    response = _invite(client, auth_headers, event_id, "yael@example.com")

    assert response.status_code == 409
    assert response.json()["detail"] == "המשתמשת כבר הוזמנה לאירוע"


def test_us121_unique_violation_becomes_duplicate_error(monkeypatch):
    """ה-repository מזהה הפרת unique (23505) ומתרגם אותה לחריגה ייעודית."""

    import invitation_repository

    class UniqueViolation(Exception):
        code = "23505"

    class FailingClient:
        def table(self, _name):
            return self

        def insert(self, _row):
            return self

        def execute(self):
            raise UniqueViolation("duplicate key value")

    monkeypatch.setattr(database, "get_client", lambda: FailingClient())

    with pytest.raises(invitation_repository.DuplicateInvitationError):
        invitation_repository.create_invitation("e1", "u1", "u2")


def test_us121_organizer_cannot_invite_herself(client, auth_headers, event_id):
    """מקרה קצה: המארגנת כבר באירוע, ואין טעם להזמין אותה."""

    response = _invite(client, auth_headers, event_id, "thaliva@acad.jct.ac.il")

    assert response.status_code == 422


def test_us121_ac4_invitation_grants_no_management_rights(
    client, auth_headers, guest_headers, event_id
):
    """קריטריון 4: מוזמנת לא יכולה לערוך את האירוע."""

    _invite(client, auth_headers, event_id, "yael@example.com")

    response = client.patch(
        f"/api/events/{event_id}", json={"name": "שם חדש"}, headers=guest_headers
    )

    assert response.status_code == 403


def test_us121_ac4_invitee_cannot_invite_others(
    client, auth_headers, guest_headers, stranger_headers, event_id
):
    """קריטריון 4: רק המארגנת מזמינה. מוזמנת מקבלת 403."""

    _invite(client, auth_headers, event_id, "yael@example.com")

    response = _invite(client, guest_headers, event_id, "hila@example.com")

    assert response.status_code == 403


def test_us121_ac5_pending_invitee_cannot_view_event(
    client, auth_headers, guest_headers, event_id
):
    """קריטריון 5: הזמנה שעוד לא אושרה לא נותנת גישה לאירוע."""

    _invite(client, auth_headers, event_id, "yael@example.com")

    response = client.get(f"/api/events/{event_id}", headers=guest_headers)

    assert response.status_code == 404


def test_us121_cannot_invite_to_cancelled_event(
    client, auth_headers, guest_headers, event_id
):
    """מקרה קצה: אירוע מבוטל. אין הזמנות חדשות."""

    _cancel_directly(event_id)

    response = _invite(client, auth_headers, event_id, "yael@example.com")

    assert response.status_code == 409


def test_us121_invite_to_missing_event_returns_404(client, auth_headers):
    """מקרה קצה: אירוע שלא קיים."""

    response = _invite(
        client,
        auth_headers,
        "00000000-0000-0000-0000-000000000000",
        "yael@example.com"
    )

    assert response.status_code == 404


def test_us121_invite_requires_authentication(client, event_id):
    """דרישת אבטחה: בלי טוקן מקבלים 401."""

    response = client.post(
        f"/api/events/{event_id}/invitations", json={"email": "a@b.com"}
    )

    assert response.status_code == 401


def test_us121_only_organizer_can_invite(
    client, stranger_headers, guest_headers, event_id
):
    """דרישת אבטחה: משתמשת אחרת מקבלת 403."""

    response = _invite(client, stranger_headers, event_id, "yael@example.com")

    assert response.status_code == 403


def test_us121_invitee_list_requires_authentication(client, event_id):
    """דרישת אבטחה: רשימת המוזמנים דורשת התחברות."""

    assert client.get(f"/api/events/{event_id}/invitations").status_code == 401


def test_us121_only_organizer_sees_invitee_list(
    client, stranger_headers, event_id
):
    """דרישת אבטחה: רק המארגנת רואה את רשימת המוזמנים."""

    response = client.get(
        f"/api/events/{event_id}/invitations", headers=stranger_headers
    )

    assert response.status_code == 403
