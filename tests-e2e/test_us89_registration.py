"""סיפור משתמש 89 – יצירת חשבון משתמש חדש."""

from playwright.sync_api import Page, expect

from conftest import unique_email
from helpers import (
    expect_main_screen,
    fill_registration,
    open_registration,
    register,
)


def test_registration_form_shows_required_fields(page: Page, client_url: str):
    """קריטריון 1: הטופס כולל שם מלא, לשון פנייה וכתובת דוא\"ל."""

    open_registration(page, client_url)

    expect(page.locator("#full-name")).to_be_visible()
    expect(page.locator("#email")).to_be_visible()
    expect(page.locator("#username")).to_be_visible()
    expect(page.locator("#password")).to_be_visible()
    expect(page.get_by_role("button", name="אישה (לשון נקבה)")).to_be_visible()
    expect(page.get_by_role("button", name="גבר (לשון זכר)")).to_be_visible()


def test_registration_requires_all_fields(page: Page, client_url: str):
    """קריטריון 2: לא ניתן להשלים הרשמה ללא מילוי השדות הנדרשים."""

    open_registration(page, client_url)
    page.get_by_role("button", name="הרשמה והמשך").click()

    expect(page.get_by_text("יש למלא שם משתמש וסיסמה")).to_be_visible()


def test_registration_rejects_invalid_email(page: Page, client_url: str):
    """קריטריון 3: כתובת דוא\"ל שאינה תקינה נדחית."""

    open_registration(page, client_url)

    fill_registration(
        page,
        {
            "full_name": "דנה לוי",
            "username": "dana.levi",
            "email": "not-an-email",
            "password": "Password123",
            "salutation": "female"
        }
    )

    page.get_by_role("button", name="הרשמה והמשך").click()

    expect(
        page.get_by_role("heading", name="חיפוש משתמשים לפי דוא\"ל")
    ).not_to_be_visible()


def test_registration_creates_account(page: Page, client_url: str, new_account):
    """קריטריון 5: הרשמה תקינה מעבירה למסך הראשי בלשון הפנייה שנבחרה."""

    register(page, client_url, new_account)

    expect_main_screen(page)
    expect(page.get_by_text("ברוכה הבאה")).to_be_visible()


def test_registration_rejects_duplicate_email(
    page: Page,
    client_url: str,
    existing_account
):
    """קריטריונים 4 ו-6: אין ליצור חשבון שני לאותה כתובת דוא\"ל."""

    register(
        page,
        client_url,
        {
            "full_name": "שם אחר לגמרי",
            "username": "another.user",
            "email": existing_account["email"],
            "password": "Password123",
            "salutation": "male"
        }
    )

    expect(page.get_by_text("כבר רשומה במערכת")).to_be_visible()
