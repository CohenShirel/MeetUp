"""הגדרות משותפות לבדיקות המערכת."""

import os
import uuid

import pytest


# כתובות המערכת. ניתן לשנות אותן במשתני סביבה בעת ההרצה.
CLIENT_URL = os.getenv("E2E_CLIENT_URL", "http://localhost:3000")
API_URL = os.getenv("E2E_API_URL", "http://localhost:8000")


def unique_email() -> str:
    """מייצר כתובת דוא\"ל ייחודית, כדי שכל הרצה תתחיל מחשבון נקי."""

    return f"e2e-{uuid.uuid4().hex[:10]}@example.com"


@pytest.fixture
def client_url() -> str:
    """כתובת אפליקציית הלקוח."""

    return CLIENT_URL


@pytest.fixture
def new_account() -> dict:
    """פרטי חשבון חדש שטרם נרשם."""

    email = unique_email()

    return {
        "full_name": "טליה חליוה",
        "username": email.split("@")[0],
        "email": email,
        "password": "Password123",
        "salutation": "female"
    }


@pytest.fixture
def existing_account(page) -> dict:
    """חשבון שכבר קיים במערכת, שנוצר ישירות מול השרת."""

    email = unique_email()
    account = {
        "full_name": "רוני כהן",
        "username": email.split("@")[0],
        "email": email,
        "password": "Password123",
        "salutation": "female"
    }

    return _create_account(page, account)


@pytest.fixture
def second_account(page) -> dict:
    """חשבון נוסף, לבדיקות החיפוש."""

    email = unique_email()
    account = {
        "full_name": "יעל ברק",
        "username": email.split("@")[0],
        "email": email,
        "password": "Password123",
        "salutation": "female"
    }

    return _create_account(page, account)


def _create_account(page, account: dict) -> dict:
    """יוצר חשבון מול השרת ומחזיר את פרטיו, המזהה והטוקן שלו."""

    response = page.request.post(f"{API_URL}/api/register", data=account)

    assert response.ok, f"יצירת חשבון הכנה נכשלה: {response.status}"

    body = response.json()

    return {
        **account,
        "id": body["user"]["id"],
        "access_token": body["access_token"]
    }
