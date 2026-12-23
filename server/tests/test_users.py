"""בדיקות לסיפורי משתמש 90 (פרופיל) ו-92 (חיפוש משתמשים)."""

import security


def _register_other_user(client):
    """יוצר משתמשת נוספת לצורך בדיקות ההרשאה והחיפוש."""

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

    assert response.status_code == 201

    return response.json()


# ---------------------------------------------------------------------------
# US 90 – צפייה בפרופיל המשתמש
# ---------------------------------------------------------------------------

def test_profile_shows_own_details(client, auth_headers):
    """קריטריונים 2, 3 ו-4: הפרופיל מציג שם, דוא\"ל ולשון פנייה."""

    response = client.get("/api/users/me", headers=auth_headers)

    assert response.status_code == 200

    body = response.json()

    assert body["full_name"] == "טליה חליוה"
    assert body["email"] == "thaliva@acad.jct.ac.il"
    assert body["salutation"] == "female"
    assert body["salutation_label"] == "לשון נקבה"
    assert body["salutation_badge"] == "אישה"


def test_profile_requires_authentication(client):
    """דרישת אבטחה: אין גישה לפרופיל ללא התחברות."""

    response = client.get("/api/users/me")

    assert response.status_code == 401


def test_profile_rejects_invalid_token(client):
    """דרישת אבטחה: טוקן מזויף אינו מקנה גישה."""

    response = client.get(
        "/api/users/me",
        headers={"Authorization": "Bearer not.a.real.token"}
    )

    assert response.status_code == 401


def test_profile_of_another_user_is_rejected(client, auth_headers):
    """קריטריון 5: ניסיון לצפות בפרופיל של משתמשת אחרת נדחה."""

    other_user = _register_other_user(client)

    response = client.get(
        f"/api/users/{other_user['user']['id']}",
        headers=auth_headers
    )

    assert response.status_code == 403


def test_own_profile_by_id_is_allowed(client, auth_headers, registered_user):
    """המשתמשת רשאית לפנות לפרופיל שלה גם לפי המזהה שלה."""

    response = client.get(
        f"/api/users/{registered_user['user']['id']}",
        headers=auth_headers
    )

    assert response.status_code == 200
    assert response.json()["email"] == "thaliva@acad.jct.ac.il"


def test_expired_token_is_rejected(client, auth_headers, monkeypatch):
    """דרישת אבטחה: טוקן שפג תוקפו מחייב התחברות מחדש."""

    monkeypatch.setattr(security.config, "ACCESS_TOKEN_EXPIRE_MINUTES", -1)

    expired_token = security.create_access_token("123", "x@example.com")

    response = client.get(
        "/api/users/me",
        headers={"Authorization": f"Bearer {expired_token}"}
    )

    assert response.status_code == 401
    assert "פג" in response.json()["detail"]


# ---------------------------------------------------------------------------
# US 92 – חיפוש משתמשים
# ---------------------------------------------------------------------------

def test_search_finds_existing_user(client, auth_headers):
    """קריטריון 2: המשתמשת המתאימה מוצגת כאשר נמצא חשבון."""

    other_user = _register_other_user(client)

    response = client.get(
        "/api/users/search",
        params={"email": "YAEL@example.com"},
        headers=auth_headers
    )

    assert response.status_code == 200

    body = response.json()

    assert body["found"] is True
    assert body["result"]["id"] == other_user["user"]["id"]
    assert body["result"]["full_name"] == "יעל ברק"


def test_search_returns_message_when_not_found(client, auth_headers):
    """קריטריון 3: הודעה מתאימה כאשר לא נמצאה משתמשת."""

    response = client.get(
        "/api/users/search",
        params={"email": "nobody@example.com"},
        headers=auth_headers
    )

    assert response.status_code == 200

    body = response.json()

    assert body["found"] is False
    assert body["result"] is None
    assert "לא נמצאה" in body["message"]


def test_search_rejects_own_account(client, auth_headers):
    """קריטריון 4: לא ניתן לחפש את החשבון של עצמי."""

    response = client.get(
        "/api/users/search",
        params={"email": "thaliva@acad.jct.ac.il"},
        headers=auth_headers
    )

    assert response.status_code == 400
    assert "החשבון שלך" in response.json()["detail"]


def test_search_rejects_invalid_email(client, auth_headers):
    """קריטריון 1: כתובת דוא\"ל שאינה תקינה נדחית."""

    response = client.get(
        "/api/users/search",
        params={"email": "not-an-email"},
        headers=auth_headers
    )

    assert response.status_code == 422


def test_search_requires_authentication(client):
    """דרישת אבטחה: החיפוש פתוח למשתמשות מחוברות בלבד."""

    response = client.get(
        "/api/users/search",
        params={"email": "yael@example.com"}
    )

    assert response.status_code == 401


# ---------------------------------------------------------------------------
# US 91 – בחירת לשון פנייה והתאמה אישית
# ---------------------------------------------------------------------------

def test_salutation_can_be_changed(client, auth_headers):
    """קריטריון 2: הבחירה נשמרת בפרטי המשתמשת."""

    response = client.patch(
        "/api/users/me/salutation",
        json={"salutation": "male"},
        headers=auth_headers
    )

    assert response.status_code == 200

    body = response.json()

    assert body["salutation"] == "male"
    assert body["salutation_label"] == "לשון זכר"
    assert body["salutation_badge"] == "גבר"


def test_changed_salutation_is_returned_by_the_profile(client, auth_headers):
    """קריטריונים 3 ו-4: הטקסטים נגזרים מהבחירה השמורה."""

    client.patch(
        "/api/users/me/salutation",
        json={"salutation": "male"},
        headers=auth_headers
    )

    profile = client.get("/api/users/me", headers=auth_headers)

    assert profile.status_code == 200
    assert profile.json()["salutation_label"] == "לשון זכר"


def test_salutation_rejects_unknown_value(client, auth_headers):
    """ערך שאינו אחת משתי האפשרויות נדחה."""

    response = client.patch(
        "/api/users/me/salutation",
        json={"salutation": "neutral"},
        headers=auth_headers
    )

    assert response.status_code == 422


def test_salutation_requires_authentication(client):
    """דרישת אבטחה: אין לשנות לשון פנייה ללא התחברות."""

    response = client.patch(
        "/api/users/me/salutation",
        json={"salutation": "male"}
    )

    assert response.status_code == 401


def test_salutation_change_does_not_affect_other_users(
    client,
    auth_headers,
    registered_user
):
    """קריטריון 2: השינוי נשמר אצל המשתמשת המחוברת בלבד."""

    other = client.post(
        "/api/register",
        json={
            "full_name": "יעל ברק",
            "username": "yael2",
            "password": "Password123",
            "email": "yael2@example.com",
            "salutation": "female"
        }
    ).json()

    client.patch(
        "/api/users/me/salutation",
        json={"salutation": "male"},
        headers=auth_headers
    )

    other_profile = client.get(
        "/api/users/me",
        headers={"Authorization": f"Bearer {other['access_token']}"}
    )

    assert other_profile.json()["salutation"] == "female"
