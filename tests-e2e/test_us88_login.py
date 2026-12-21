"""סיפור משתמש 88 – התחברות למערכת בשם משתמש ובסיסמה."""

from playwright.sync_api import Page, expect

from helpers import expect_main_screen, login, open_login


def test_login_form_shows_username_and_password_fields(page: Page, client_url: str):
    """קריטריון 1: מסך הכניסה כולל שם משתמש וסיסמה."""

    open_login(page, client_url)

    expect(page.locator("#username")).to_be_visible()
    expect(page.locator("#password")).to_be_visible()


def test_login_with_matching_details(
    page: Page,
    client_url: str,
    existing_account
):
    """קריטריונים 2, 3 ו-5: פרטים תקינים מעבירים למסך הראשי."""

    login(
        page,
        client_url,
        existing_account["username"],
        existing_account["password"]
    )

    expect_main_screen(page)


def test_login_with_wrong_password_is_rejected(
    page: Page,
    client_url: str,
    existing_account
):
    """קריטריון 4: סיסמה שגויה נדחית בהודעה ברורה."""

    login(page, client_url, existing_account["username"], "WrongPassword")

    expect(page.get_by_text("שם המשתמש או הסיסמה שגויים")).to_be_visible()


def test_login_with_unknown_user_is_rejected(page: Page, client_url: str):
    """קריטריון 4: שם משתמש שאינו קיים מקבל את אותה הודעה בדיוק."""

    login(page, client_url, "no-such-user", "Password123")

    expect(page.get_by_text("שם המשתמש או הסיסמה שגויים")).to_be_visible()
