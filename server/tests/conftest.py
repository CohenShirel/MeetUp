"""הכנת סביבת הבדיקות: משתני סביבה, לקוח מזויף ולקוח HTTP."""

import os

import pytest


# משתני הסביבה חייבים להיות מוגדרים לפני טעינת מודולי השרת
os.environ.setdefault("SUPABASE_URL", "https://test.supabase.co")
os.environ.setdefault("SUPABASE_KEY", "test-key")
os.environ.setdefault("JWT_SECRET", "test-secret-for-unit-tests")

from fastapi.testclient import TestClient  # noqa: E402

import database  # noqa: E402
import security  # noqa: E402
from main import app  # noqa: E402
from tests.fake_supabase import FakeSupabaseClient  # noqa: E402


@pytest.fixture
def fake_database():
    """מחבר את השרת ללקוח Supabase מזויף ונקי בכל בדיקה."""

    client = FakeSupabaseClient()
    database.set_client(client)

    security.login_attempts.reset("")
    security.login_attempts._attempts.clear()
    security.login_attempts._blocked_until.clear()

    yield client

    database.set_client(None)


@pytest.fixture
def client(fake_database):
    """לקוח HTTP לבדיקת נתיבי השרת."""

    return TestClient(app)


@pytest.fixture
def registered_user(client):
    """יוצר משתמשת רשומה ומחזיר את פרטיה ואת הטוקן שלה."""

    response = client.post(
        "/api/register",
        json={
            "full_name": "טליה חליוה",
            "username": "Thaliva",
            "password": "Password123",
            "email": "Thaliva@acad.jct.ac.il",
            "salutation": "female"
        }
    )

    assert response.status_code == 201

    return response.json()


@pytest.fixture
def auth_headers(registered_user):
    """כותרת ההרשאה של המשתמשת הרשומה."""

    return {
        "Authorization": f"Bearer {registered_user['access_token']}"
    }
