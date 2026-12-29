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


def test_us121_ac1_organizer_can_invite_from_her_friends_list(
    client, auth_headers, guest_headers, event_id
):
    """קריטריון 1: מה שרשימת החברים מחזירה מספיק כדי להזמין חברה לאירוע."""

    request = client.post(
        "/api/friends/requests",
        json={"receiver_id": int(_user_id(client, guest_headers))},
        headers=auth_headers
    ).json()
    client.post(
        f"/api/friends/requests/{request['id']}/accept", headers=guest_headers
    )

    friend = client.get("/api/friends", headers=auth_headers).json()[0]
    response = _invite(client, auth_headers, event_id, friend["email"])

    assert response.status_code == 201
    # המסך מסתיר חברה שכבר הוזמנה לפי השוואת המזהים האלה
    assert response.json()["user_id"] == friend["id"]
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


# ---------------------------------------------------------------------------
# US 126 – רק המארגנת ומי שאישרה הזמנה רואות את האירוע
# ---------------------------------------------------------------------------

def _accept_directly(event_id, user_id):
    """מסמנת הזמנה כמאושרת ישירות ב-DB המזויף (האישור עצמו הוא US 125)."""

    for row in database.get_client().tables["event_invitations"].rows:
        if row["event_id"] == event_id and str(row["user_id"]) == str(user_id):
            row["status"] = "accepted"


def _invite_and_accept(client, organizer_headers, guest_headers, event_id, email):
    _invite(client, organizer_headers, event_id, email)
    _accept_directly(event_id, _user_id(client, guest_headers))


def test_us126_ac1_organizer_can_view_and_manage(client, auth_headers, event_id):
    """קריטריון 1: המארגנת צופה באירוע ומנהלת אותו."""

    view = client.get(f"/api/events/{event_id}", headers=auth_headers)
    edit = client.patch(
        f"/api/events/{event_id}", json={"name": "שם חדש"}, headers=auth_headers
    )

    assert view.status_code == 200
    assert view.json()["is_organizer"] is True
    assert edit.status_code == 200


def test_us126_ac2_accepted_invitee_can_view_event(
    client, auth_headers, guest_headers, event_id
):
    """קריטריון 2: מוזמנת שאישרה רואה את האירוע, אבל לא כמארגנת."""

    _invite_and_accept(
        client, auth_headers, guest_headers, event_id, "yael@example.com"
    )

    response = client.get(f"/api/events/{event_id}", headers=guest_headers)

    assert response.status_code == 200
    assert response.json()["name"] == "פיקניק בפארק"
    assert response.json()["is_organizer"] is False


def test_us126_ac3_pending_invitee_cannot_view_event(
    client, auth_headers, guest_headers, event_id
):
    """קריטריון 3: מוזמנת שטרם אישרה לא רואה את פרטי האירוע."""

    _invite(client, auth_headers, event_id, "yael@example.com")

    response = client.get(f"/api/events/{event_id}", headers=guest_headers)

    assert response.status_code == 404
    assert "description" not in response.json()


def test_us126_ac4_each_invitation_is_checked_independently(
    client, auth_headers, guest_headers, stranger_headers, event_id
):
    """קריטריון 4: האישור של אחת לא פותח את האירוע לאחרת."""

    _invite_and_accept(
        client, auth_headers, guest_headers, event_id, "yael@example.com"
    )
    _invite(client, auth_headers, event_id, "hila@example.com")

    assert client.get(
        f"/api/events/{event_id}", headers=guest_headers
    ).status_code == 200
    assert client.get(
        f"/api/events/{event_id}", headers=stranger_headers
    ).status_code == 404


def test_us126_ac5_group_membership_does_not_grant_access(
    client, auth_headers, guest_headers
):
    """קריטריון 5: חברה בקבוצה של האירוע, בלי הזמנה מאושרת, לא רואה אותו."""

    me = _user_id(client, auth_headers)
    guest = _user_id(client, guest_headers)
    fake = database.get_client()
    group = fake.table("groups").insert(
        {"name": "חוג קריאה", "owner_id": me}
    ).execute().data[0]
    fake.table("group_members").insert(
        {"group_id": group["id"], "user_id": me, "role": "admin"}
    )
    fake.table("group_members").insert(
        {"group_id": group["id"], "user_id": guest, "role": "member"}
    )
    event_id = _create_event(client, auth_headers, group_ids=[group["id"]])

    view = client.get(f"/api/events/{event_id}", headers=guest_headers)
    mine = client.get("/api/me/events", headers=guest_headers)

    assert view.status_code == 404
    assert mine.json() == []


def test_us126_ac6_unrelated_user_cannot_view_event(
    client, stranger_headers, event_id
):
    """קריטריון 6: מי שאינה המארגנת ולא אישרה הזמנה מקבלת 404."""

    response = client.get(f"/api/events/{event_id}", headers=stranger_headers)

    assert response.status_code == 404


def test_us126_ac7_my_events_lists_organized_and_accepted_only(
    client, auth_headers, guest_headers, stranger_headers
):
    """קריטריון 7: ברשימה שלי יש רק אירועים שאני מארגנת או שאישרתי."""

    accepted = _create_event(client, auth_headers, name="אישרתי")
    pending = _create_event(client, auth_headers, name="ממתינה")
    _create_event(client, auth_headers, name="לא הוזמנתי")
    own = _create_event(client, guest_headers, name="שלי")

    _invite_and_accept(
        client, auth_headers, guest_headers, accepted, "yael@example.com"
    )
    _invite(client, auth_headers, pending, "yael@example.com")

    response = client.get("/api/me/events", headers=guest_headers)

    assert response.status_code == 200
    by_id = {event["id"]: event for event in response.json()}
    assert set(by_id) == {accepted, own}
    assert by_id[own]["is_organizer"] is True
    assert by_id[accepted]["is_organizer"] is False


def test_us126_ac9_viewer_cannot_edit_event(
    client, auth_headers, guest_headers, event_id
):
    """קריטריון 9: הרשאת צפייה לא מאפשרת לערוך (ביטול ומחיקה: US 116/117)."""

    _invite_and_accept(
        client, auth_headers, guest_headers, event_id, "yael@example.com"
    )

    response = client.patch(
        f"/api/events/{event_id}", json={"name": "שם אחר"}, headers=guest_headers
    )

    assert response.status_code == 403


def test_us126_ac10_removed_invitee_loses_access_immediately(
    client, auth_headers, guest_headers, event_id
):
    """קריטריון 10: כשמוזמנת מוסרת (ההזמנה נמחקת), הגישה נשללת מיד."""

    _invite_and_accept(
        client, auth_headers, guest_headers, event_id, "yael@example.com"
    )
    assert client.get(
        f"/api/events/{event_id}", headers=guest_headers
    ).status_code == 200

    (
        database.get_client()
        .table("event_invitations")
        .delete()
        .eq("event_id", event_id)
        .execute()
    )

    assert client.get(
        f"/api/events/{event_id}", headers=guest_headers
    ).status_code == 404
    assert client.get("/api/me/events", headers=guest_headers).json() == []


def test_us126_ac11_cancelled_event_is_hidden_from_invitees(
    client, auth_headers, guest_headers, event_id
):
    """קריטריון 11 (כללי US 116): אירוע מבוטל נעלם למוזמנות, והמארגנת עדיין רואה."""

    _invite_and_accept(
        client, auth_headers, guest_headers, event_id, "yael@example.com"
    )
    _cancel_directly(event_id)

    assert client.get(
        f"/api/events/{event_id}", headers=guest_headers
    ).status_code == 404
    assert client.get("/api/me/events", headers=guest_headers).json() == []
    assert client.get(
        f"/api/events/{event_id}", headers=auth_headers
    ).status_code == 200


def test_us126_view_requires_authentication(client, event_id):
    """דרישת אבטחה: בלי טוקן מקבלים 401."""

    assert client.get(f"/api/events/{event_id}").status_code == 401


def test_us126_shared_dependency_for_team_routes(
    client, auth_headers, guest_headers, stranger_headers, event_id
):
    """הפונקציה המשותפת עובדת כ-Depends בכל נתיב חדש של הצוות."""

    from fastapi import Depends, FastAPI
    from fastapi.testclient import TestClient

    from event_access import get_accessible_event

    app = FastAPI()

    @app.get("/demo/{event_id}")
    def demo(event: dict = Depends(get_accessible_event)):
        return {"id": event["id"]}

    _invite_and_accept(
        client, auth_headers, guest_headers, event_id, "yael@example.com"
    )
    demo_client = TestClient(app)

    assert demo_client.get(
        f"/demo/{event_id}", headers=guest_headers
    ).status_code == 200
    assert demo_client.get(
        f"/demo/{event_id}", headers=stranger_headers
    ).status_code == 404
    assert demo_client.get(f"/demo/{event_id}").status_code == 401


# ---------------------------------------------------------------------------
# US 125 – אישור הזמנה לאירוע
# ---------------------------------------------------------------------------

def _accept(client, headers, event_id):
    return client.post(f"/api/events/{event_id}/accept", headers=headers)


def test_us125_ac1_invitee_can_accept_invitation(
    client, auth_headers, guest_headers, event_id
):
    """קריטריון 1: מוזמנת מאשרת את ההזמנה שלה."""

    _invite(client, auth_headers, event_id, "yael@example.com")

    response = _accept(client, guest_headers, event_id)

    assert response.status_code == 200
    assert response.json() == {"event_id": event_id, "status": "accepted"}


def test_us125_ac2_each_invitee_accepts_on_her_own(
    client, auth_headers, guest_headers, stranger_headers, event_id
):
    """קריטריון 2: כל מוזמנת מאשרת בנפרד, והאישור של אחת לא מאשר את השנייה."""

    _invite(client, auth_headers, event_id, "yael@example.com")
    _invite(client, auth_headers, event_id, "hila@example.com")

    _accept(client, guest_headers, event_id)

    statuses = {
        row["email"]: row["status"]
        for row in client.get(
            f"/api/events/{event_id}/invitations", headers=auth_headers
        ).json()
    }

    assert statuses == {
        "yael@example.com": "accepted",
        "hila@example.com": "pending",
    }


def test_us125_ac3_status_becomes_accepted(
    client, auth_headers, guest_headers, event_id
):
    """קריטריון 3: אחרי האישור מצב ההזמנה הוא "אושרה"."""

    _invite(client, auth_headers, event_id, "yael@example.com")
    _accept(client, guest_headers, event_id)

    invitees = client.get(
        f"/api/events/{event_id}/invitations", headers=auth_headers
    ).json()

    assert invitees[0]["status"] == "accepted"


def test_us125_ac4_access_is_granted_immediately(
    client, auth_headers, guest_headers, event_id
):
    """קריטריון 4: מיד אחרי האישור המוזמנת רואה את האירוע."""

    _invite(client, auth_headers, event_id, "yael@example.com")

    assert client.get(
        f"/api/events/{event_id}", headers=guest_headers
    ).status_code == 404

    _accept(client, guest_headers, event_id)

    assert client.get(
        f"/api/events/{event_id}", headers=guest_headers
    ).status_code == 200


def test_us125_ac5_no_need_to_wait_for_other_invitees(
    client, auth_headers, guest_headers, stranger_headers, event_id
):
    """קריטריון 5: הגישה לא תלויה באישור של מוזמנות אחרות."""

    _invite(client, auth_headers, event_id, "yael@example.com")
    _invite(client, auth_headers, event_id, "hila@example.com")

    _accept(client, guest_headers, event_id)

    assert client.get(
        f"/api/events/{event_id}", headers=guest_headers
    ).status_code == 200


def test_us125_ac6_invitee_who_did_not_accept_cannot_view(
    client, auth_headers, guest_headers, event_id
):
    """קריטריון 6: בלי אישור אין צפייה בפרטי האירוע."""

    _invite(client, auth_headers, event_id, "yael@example.com")

    assert client.get(
        f"/api/events/{event_id}", headers=guest_headers
    ).status_code == 404


def test_us125_ac7_accepting_grants_no_management_rights(
    client, auth_headers, guest_headers, stranger_headers, event_id
):
    """קריטריון 7: אחרי האישור עדיין אין עריכה (ביטול ומחיקה: US 116/117) או הזמנה."""

    _invite(client, auth_headers, event_id, "yael@example.com")
    _accept(client, guest_headers, event_id)

    edit = client.patch(
        f"/api/events/{event_id}", json={"name": "שם אחר"}, headers=guest_headers
    )
    invite = _invite(client, guest_headers, event_id, "hila@example.com")

    assert edit.status_code == 403
    assert invite.status_code == 403


def test_us125_ac8_must_be_logged_in_to_accept(
    client, auth_headers, guest_headers, event_id
):
    """קריטריון 8: מי שלא מחוברת (או לא רשומה) מקבלת 401 ונדרשת להתחבר."""

    _invite(client, auth_headers, event_id, "yael@example.com")

    assert client.post(f"/api/events/{event_id}/accept").status_code == 401


def test_us125_cannot_accept_without_invitation(
    client, stranger_headers, event_id
):
    """דרישת אבטחה: מי שלא הוזמנה לא יכולה "לאשר" ולקבל גישה. 404, בלי לחשוף."""

    assert _accept(client, stranger_headers, event_id).status_code == 404
    assert client.get(
        f"/api/events/{event_id}", headers=stranger_headers
    ).status_code == 404


def test_us125_accept_twice_is_harmless(
    client, auth_headers, guest_headers, event_id
):
    """מקרה קצה: אישור כפול מחזיר שוב "אושרה"."""

    _invite(client, auth_headers, event_id, "yael@example.com")
    _accept(client, guest_headers, event_id)

    response = _accept(client, guest_headers, event_id)

    assert response.status_code == 200
    assert response.json()["status"] == "accepted"


def test_us125_cannot_accept_invitation_to_cancelled_event(
    client, auth_headers, guest_headers, event_id
):
    """מקרה קצה: אירוע מבוטל. לפי US 116 הוא לא נגיש למוזמנות."""

    _invite(client, auth_headers, event_id, "yael@example.com")
    _cancel_directly(event_id)

    assert _accept(client, guest_headers, event_id).status_code == 404


def test_us125_accept_missing_event_returns_404(client, guest_headers):
    """מקרה קצה: אירוע שלא קיים או מזהה לא תקין."""

    assert _accept(client, guest_headers, "not-a-uuid").status_code == 404
    assert _accept(
        client, guest_headers, "00000000-0000-0000-0000-000000000000"
    ).status_code == 404


def test_us125_my_pending_invitations_lists_only_mine(
    client, auth_headers, guest_headers, stranger_headers
):
    """ההזמנות שלי: רק הזמנות ממתינות שלי, עם שם האירוע ושם המארגנת."""

    waiting = _create_event(client, auth_headers, name="ממתינה")
    accepted = _create_event(client, auth_headers, name="אושרה")
    other = _create_event(client, auth_headers, name="של הילה")

    _invite(client, auth_headers, waiting, "yael@example.com")
    _invite(client, auth_headers, accepted, "yael@example.com")
    _invite(client, auth_headers, other, "hila@example.com")
    _accept(client, guest_headers, accepted)

    response = client.get("/api/invitations/mine", headers=guest_headers)

    assert response.status_code == 200
    assert [row["event_id"] for row in response.json()] == [waiting]
    assert response.json()[0]["event_name"] == "ממתינה"
    assert response.json()[0]["organizer_name"] == "טליה חליוה"
    assert "description" not in response.json()[0]


def test_us125_my_pending_invitations_skip_cancelled_events(
    client, auth_headers, guest_headers, event_id
):
    """מקרה קצה: הזמנה לאירוע שבוטל לא מוצגת."""

    _invite(client, auth_headers, event_id, "yael@example.com")
    _cancel_directly(event_id)

    assert client.get(
        "/api/invitations/mine", headers=guest_headers
    ).json() == []


def test_us125_my_pending_invitations_empty(client, guest_headers):
    """מקרה קצה: בלי הזמנות מקבלים רשימה ריקה."""

    assert client.get(
        "/api/invitations/mine", headers=guest_headers
    ).json() == []


def test_us125_my_pending_invitations_require_authentication(client):
    """דרישת אבטחה: בלי טוקן מקבלים 401."""

    assert client.get("/api/invitations/mine").status_code == 401


# ---------------------------------------------------------------------------
# US 127 – הסרת מוזמנת מהאירוע
# ---------------------------------------------------------------------------

def _remove(client, headers, event_id, user_id):
    return client.delete(
        f"/api/events/{event_id}/invitations/{user_id}", headers=headers
    )


def _invitee_emails(client, headers, event_id):
    response = client.get(
        f"/api/events/{event_id}/invitations", headers=headers
    )

    return [row["email"] for row in response.json()]


def test_us127_ac3_organizer_removes_only_the_chosen_invitee(
    client, auth_headers, guest_headers, stranger_headers, event_id
):
    """קריטריון 3: המוזמנת יורדת מהרשימה, והאחרות נשארות."""

    _invite(client, auth_headers, event_id, "yael@example.com")
    _invite(client, auth_headers, event_id, "hila@example.com")

    response = _remove(
        client, auth_headers, event_id, _user_id(client, guest_headers)
    )

    assert response.status_code == 204
    assert _invitee_emails(client, auth_headers, event_id) == [
        "hila@example.com"
    ]


def test_us127_ac5_ac6_ac7_removed_invitee_loses_access_immediately(
    client, auth_headers, guest_headers, event_id
):
    """קריטריונים 5–7: גם מי שכבר אישרה לא רואה את האירוע, גם לא ברשימה."""

    _invite(client, auth_headers, event_id, "yael@example.com")
    _accept(client, guest_headers, event_id)

    _remove(client, auth_headers, event_id, _user_id(client, guest_headers))

    view = client.get(f"/api/events/{event_id}", headers=guest_headers)

    assert view.status_code == 404
    assert view.json()["detail"] == "האירוע לא נמצא"
    assert client.get("/api/me/events", headers=guest_headers).json() == []
    # ההזמנה נמחקה, ולכן אי אפשר לאשר אותה שוב ולחזור לאירוע
    assert _accept(client, guest_headers, event_id).status_code == 404


def test_us127_ac4_invited_again_must_accept_again(
    client, auth_headers, guest_headers, event_id
):
    """קריטריון 4: אפשר להזמין שוב, והגישה נפתחת רק אחרי אישור חדש."""

    _invite(client, auth_headers, event_id, "yael@example.com")
    _accept(client, guest_headers, event_id)
    _remove(client, auth_headers, event_id, _user_id(client, guest_headers))

    again = _invite(client, auth_headers, event_id, "yael@example.com")

    assert again.status_code == 201
    assert again.json()["status"] == "pending"
    assert client.get(
        f"/api/events/{event_id}", headers=guest_headers
    ).status_code == 404


def test_us127_ac1_only_organizer_can_remove(
    client, auth_headers, guest_headers, stranger_headers, event_id
):
    """קריטריון 1: מוזמנת שאישרה ומשתמשת אחרת מקבלות 403, והרשימה לא משתנה."""

    _invite(client, auth_headers, event_id, "yael@example.com")
    _accept(client, guest_headers, event_id)
    guest_id = _user_id(client, guest_headers)

    assert _remove(
        client, guest_headers, event_id, guest_id
    ).status_code == 403
    assert _remove(
        client, stranger_headers, event_id, guest_id
    ).status_code == 403
    assert _invitee_emails(client, auth_headers, event_id) == [
        "yael@example.com"
    ]


def test_us127_ac9_cannot_remove_after_cancel(
    client, auth_headers, guest_headers, event_id
):
    """קריטריון 9: רשימת המוזמנות של אירוע מבוטל לא משתנה."""

    _invite(client, auth_headers, event_id, "yael@example.com")
    _cancel_directly(event_id)

    response = _remove(
        client, auth_headers, event_id, _user_id(client, guest_headers)
    )

    assert response.status_code == 409
    assert _invitee_emails(client, auth_headers, event_id) == [
        "yael@example.com"
    ]


def _create_poll_with_votes(client, auth_headers, guest_headers):
    """אירוע עם סקר, שהמארגנת והמוזמנת הצביעו בו לאותו מועד."""

    event_id = _create_event(
        client,
        auth_headers,
        date_mode="poll",
        poll_deadline="2030-01-01T10:00:00Z",
        date_options=["2030-01-02T10:00:00Z", "2030-01-03T10:00:00Z"]
    )
    _invite(client, auth_headers, event_id, "yael@example.com")
    _accept(client, guest_headers, event_id)

    event = client.get(f"/api/events/{event_id}", headers=auth_headers).json()
    option_id = event["poll_options"][0]["id"]

    for headers in (auth_headers, guest_headers):
        client.put(
            f"/api/events/{event_id}/votes",
            json={"option_ids": [option_id]},
            headers=headers
        )

    assert _vote_counts(client, auth_headers, event_id) == [2, 0]

    return event_id


def _vote_counts(client, headers, event_id):
    event = client.get(f"/api/events/{event_id}", headers=headers).json()

    return [option["vote_count"] for option in event["poll_options"]]


def test_us127_removed_invitee_votes_are_deleted(
    client, auth_headers, guest_headers
):
    """ההצבעות של מי שהוסרה לא נספרות יותר, ושל האחרות נשארות."""

    event_id = _create_poll_with_votes(client, auth_headers, guest_headers)

    _remove(client, auth_headers, event_id, _user_id(client, guest_headers))

    assert _vote_counts(client, auth_headers, event_id) == [1, 0]


def test_us127_failed_removal_can_be_repeated(
    client, auth_headers, guest_headers, monkeypatch
):
    """כישלון במחיקת ההצבעות משאיר את המוזמנת ברשימה, ואפשר להסיר שוב."""

    import event_repository
    from errors import DatabaseError

    event_id = _create_poll_with_votes(client, auth_headers, guest_headers)
    guest_id = _user_id(client, guest_headers)

    def fail(*_args):
        raise DatabaseError("replace_user_votes failed")

    with monkeypatch.context() as patch:
        patch.setattr(event_repository, "replace_user_votes", fail)

        assert _remove(
            client, auth_headers, event_id, guest_id
        ).status_code == 500

    assert _invitee_emails(client, auth_headers, event_id) == [
        "yael@example.com"
    ]
    assert _remove(
        client, auth_headers, event_id, guest_id
    ).status_code == 204
    assert _vote_counts(client, auth_headers, event_id) == [1, 0]


def test_us127_remove_twice_returns_404(
    client, auth_headers, guest_headers, event_id
):
    """מקרה קצה: מי שלא ברשימה (או כבר הוסרה)."""

    _invite(client, auth_headers, event_id, "yael@example.com")
    guest_id = _user_id(client, guest_headers)

    assert _remove(
        client, auth_headers, event_id, guest_id
    ).status_code == 204
    assert _remove(
        client, auth_headers, event_id, guest_id
    ).status_code == 404


@pytest.mark.parametrize("user_id", ["abc", "0", str(2**63)])
def test_us127_invalid_user_id_is_rejected(
    client, auth_headers, event_id, user_id
):
    """מקרה קצה: מזהה שאינו bigint חוקי נעצר בוולידציה ולא מגיע ל-DB."""

    assert _remove(
        client, auth_headers, event_id, user_id
    ).status_code == 422


def test_us127_remove_requires_authentication(client, event_id):
    """דרישת אבטחה: בלי טוקן מקבלים 401."""

    assert client.delete(
        f"/api/events/{event_id}/invitations/1"
    ).status_code == 401
