"""סיפור משתמש 88 – התחברות למערכת באמצעות חשבון קיים."""

from playwright.sync_api import Page, expect

from conftest import unique_email
from helpers import expect_main_screen, login, open_login


def test_login_form_shows_name_and_email_fields(page: Page, client_url: str):
    """קריטריון 1: מסך הכניסה כולל שם משתמש וכתובת דוא\"ל."""

    open_login(page, client_url)

    expect(page.locator("#full-name")).to_be_visible()
    expect(page.locator("#email")).to_be_visible()


def test_login_with_matching_details(
    page: Page,
    client_url: str,
    existing_account
):
    """קריטריונים 2, 3 ו-5: פרטים תקינים מעבירים למסך הראשי."""

    login(
        page,
        client_url,
        existing_account["full_name"],
        existing_account["email"]
    )

    expect_main_screen(page)


def test_login_with_wrong_name_is_rejected(
    page: Page,
    client_url: str,
    existing_account
):
    """קריטריון 4: שם שאינו תואם לכתובת הדוא\"ל נדחה."""

    login(page, client_url, "מישהי אחרת", existing_account["email"])

    expect(page.get_by_text("אינם תואמים לחשבון קיים")).to_be_visible()


def test_login_with_unknown_account_is_rejected(page: Page, client_url: str):
    """קריטריון 4: חשבון שאינו קיים מקבל את אותה הודעת שגיאה בדיוק."""

    login(page, client_url, "אורחת לא רשומה", unique_email())

    expect(page.get_by_text("אינם תואמים לחשבון קיים")).to_be_visible()
