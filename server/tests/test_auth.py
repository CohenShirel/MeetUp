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
            "username": "noa",
            "password": "Password123",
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
            "username": "not-an-email",
            "password": "Password123",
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
            "username": "dana",
            "password": "Password123",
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
            "username": "thaliva",
            "password": "Password123",
            "email": "thaliva@acad.jct.ac.il",
            "salutation": "male"
        }
    )

    assert response.status_code == 409
    assert "כבר רשומה" in response.json()["detail"]


# ---------------------------------------------------------------------------
# US 88 – התחברות למערכת באמצעות שם משתמש וסיסמה
# ---------------------------------------------------------------------------

def test_login_with_matching_details(client, registered_user):
    """קריטריונים 2, 3 ו-5: פרטים תקינים מחזירים טוקן למסך הראשי."""

    response = client.post(
        "/api/login",
        json={"username": "thaliva", "password": "Password123"}
    )

    assert response.status_code == 200

    body = response.json()

    assert body["user"]["id"] == registered_user["user"]["id"]
    assert body["access_token"]

    # הטוקן מזהה את החשבון שאומת (קריטריון 6)
    payload = jwt.decode(
        body["access_token"],
        config.JWT_SECRET,
        algorithms=[config.JWT_ALGORITHM]
    )

    assert payload["sub"] == registered_user["user"]["id"]


def test_login_is_not_case_sensitive_for_the_username(client, registered_user):
    """אותיות גדולות בשם המשתמש אינן מונעות כניסה תקינה."""

    response = client.post(
        "/api/login",
        json={"username": "ThaLiva", "password": "Password123"}
    )

    assert response.status_code == 200


def test_login_with_wrong_password_is_rejected(client, registered_user):
    """קריטריון 4: סיסמה שגויה נדחית."""

    response = client.post(
        "/api/login",
        json={"username": "thaliva", "password": "WrongPassword"}
    )

    assert response.status_code == 401
    assert "שגויים" in response.json()["detail"]


def test_login_with_unknown_username_is_rejected(client):
    """קריטריון 4: שם משתמש שאינו קיים מקבל את אותה הודעה בדיוק."""

    response = client.post(
        "/api/login",
        json={"username": "nobody", "password": "Password123"}
    )

    assert response.status_code == 401
    assert "שגויים" in response.json()["detail"]


def test_password_is_never_returned(client, registered_user):
    """דרישת אבטחה: הסיסמה המוצפנת אינה חוזרת ללקוח."""

    body = client.post(
        "/api/login",
        json={"username": "thaliva", "password": "Password123"}
    ).json()

    assert "password" not in str(body)
    assert "password_hash" not in str(body)


def test_login_is_blocked_after_repeated_failures(client, registered_user):
    """דרישת אבטחה: חסימה זמנית לאחר ניסיונות כניסה כושלים חוזרים."""

    for _ in range(config.MAX_LOGIN_ATTEMPTS):
        client.post(
            "/api/login",
            json={"username": "thaliva", "password": "GuessGuess"}
        )

    response = client.post(
        "/api/login",
        json={"username": "thaliva", "password": "Password123"}
    )

    assert response.status_code == 429


def test_registration_rejects_a_taken_username(client, registered_user):
    """שם משתמש תפוס אינו מאפשר הרשמה."""

    response = client.post(
        "/api/register",
        json={
            "full_name": "מישהי אחרת",
            "username": "Thaliva",
            "email": "another@example.com",
            "password": "Password123",
            "salutation": "female"
        }
    )

    assert response.status_code == 409
    assert "שם המשתמש" in response.json()["detail"]


def test_registration_rejects_a_short_password(client):
    """סיסמה קצרה מדי נדחית."""

    response = client.post(
        "/api/register",
        json={
            "full_name": "דנה לוי",
            "username": "dana",
            "email": "dana@example.com",
            "password": "short",
            "salutation": "female"
        }
    )

    assert response.status_code == 422


def test_registration_rejects_an_invalid_username(client):
    """שם משתמש עם תווים שאינם מותרים נדחה."""

    response = client.post(
        "/api/register",
        json={
            "full_name": "דנה לוי",
            "username": "דנה לוי",
            "email": "dana2@example.com",
            "password": "Password123",
            "salutation": "female"
        }
    )

    assert response.status_code == 422
