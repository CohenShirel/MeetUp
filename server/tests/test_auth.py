"""בדיקות לסיפורי משתמש 89 (הרשמה) ו-88 (התחברות)."""

import jwt

import config


# ---------------------------------------------------------------------------
# US 89 – יצירת חשבון משתמש חדש
# ---------------------------------------------------------------------------

def test_register_creates_new_account(client):
    """קריטריון 5: הרשמה תקינה יוצרת חשבון ומכניסה למסך הראשי."""

    response = client.post(
        "/api/register",
        json={
            "full_name": "נועה כהן",
            "email": "noa@example.com",
            "salutation": "female"
        }
    )

    assert response.status_code == 201

    body = response.json()

    assert body["user"]["full_name"] == "נועה כהן"
    assert body["user"]["email"] == "noa@example.com"
    assert body["user"]["salutation"] == "female"
    assert body["access_token"]
    assert "ברוכה הבאה" in body["message"]


def test_register_requires_all_fields(client):
    """קריטריון 2: לא ניתן להירשם ללא מילוי כל השדות הנדרשים."""

    response = client.post(
        "/api/register",
        json={"email": "missing@example.com"}
    )

    assert response.status_code == 422


def test_register_rejects_invalid_email(client):
    """קריטריון 3: כתובת דוא\"ל שאינה תקינה נדחית."""

    response = client.post(
        "/api/register",
        json={
            "full_name": "דנה לוי",
            "email": "not-an-email",
            "salutation": "female"
        }
    )

    assert response.status_code == 422


def test_register_rejects_unknown_salutation(client):
    """קריטריון 1: לשון הפנייה חייבת להיות אחת מהאפשרויות שבטופס."""

    response = client.post(
        "/api/register",
        json={
            "full_name": "דנה לוי",
            "email": "dana@example.com",
            "salutation": "unknown"
        }
    )

    assert response.status_code == 422


def test_register_rejects_duplicate_email(client, registered_user):
    """קריטריון 4 ו-6: אין ליצור חשבון שני לאותה כתובת דוא\"ל."""

    response = client.post(
        "/api/register",
        json={
            "full_name": "שם אחר",
            "email": "thaliva@acad.jct.ac.il",
            "salutation": "male"
        }
    )

    assert response.status_code == 409
    assert "כבר רשומה" in response.json()["detail"]


# ---------------------------------------------------------------------------
# US 88 – התחברות למערכת באמצעות חשבון קיים
# ---------------------------------------------------------------------------

def test_login_with_matching_details(client, registered_user):
    """קריטריונים 2, 3 ו-5: פרטים תקינים מחזירים טוקן למסך הראשי."""

    response = client.post(
        "/api/login",
        json={
            "full_name": "טליה חליוה",
            "email": "thaliva@acad.jct.ac.il"
        }
    )

    assert response.status_code == 200

    body = response.json()

    assert body["user"]["id"] == registered_user["user"]["id"]
    assert body["access_token"]

    # הטוקן מזהה את החשבון שאומת בלבד (קריטריון 6)
    payload = jwt.decode(
        body["access_token"],
        config.JWT_SECRET,
        algorithms=[config.JWT_ALGORITHM]
    )

    assert payload["sub"] == registered_user["user"]["id"]


def test_login_is_not_case_sensitive(client, registered_user):
    """כתובת דוא\"ל ורווחים מיותרים אינם מונעים כניסה תקינה."""

    response = client.post(
        "/api/login",
        json={
            "full_name": "  טליה   חליוה ",
            "email": "THALIVA@acad.jct.ac.il"
        }
    )

    assert response.status_code == 200


def test_login_with_wrong_name_is_rejected(client, registered_user):
    """קריטריון 4: שם שאינו תואם לכתובת הדוא\"ל נדחה."""

    response = client.post(
        "/api/login",
        json={
            "full_name": "מישהי אחרת",
            "email": "thaliva@acad.jct.ac.il"
        }
    )

    assert response.status_code == 401
    assert "אינם תואמים" in response.json()["detail"]


def test_login_with_unknown_account_is_rejected(client):
    """קריטריון 4: חשבון שאינו קיים מקבל הודעת שגיאה."""

    response = client.post(
        "/api/login",
        json={
            "full_name": "אורחת",
            "email": "nobody@example.com"
        }
    )

    assert response.status_code == 401


def test_login_is_blocked_after_repeated_failures(client, registered_user):
    """דרישת אבטחה: חסימה זמנית לאחר ניסיונות כניסה כושלים חוזרים."""

    for _ in range(config.MAX_LOGIN_ATTEMPTS):
        client.post(
            "/api/login",
            json={
                "full_name": "ניחוש שגוי",
                "email": "thaliva@acad.jct.ac.il"
            }
        )

    response = client.post(
        "/api/login",
        json={
            "full_name": "טליה חליוה",
            "email": "thaliva@acad.jct.ac.il"
        }
    )

    assert response.status_code == 429
