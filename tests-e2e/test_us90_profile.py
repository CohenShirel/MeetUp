"""סיפור משתמש 90 – צפייה בפרופיל המשתמש."""

from playwright.sync_api import Page, expect

from conftest import API_URL
from helpers import expect_main_screen, login, open_user_menu


def test_profile_menu_shows_name_and_email(
    page: Page,
    client_url: str,
    existing_account
):
    """קריטריונים 1, 2 ו-4: התפריט מציג את שם המשתמשת וכתובת הדוא\"ל שלה."""

    login(
        page,
        client_url,
        existing_account["username"],
        existing_account["password"]
    )

    expect_main_screen(page)
    open_user_menu(page)

    expect(page.get_by_text(existing_account["full_name"])).to_be_visible()
    expect(page.get_by_text(existing_account["email"])).to_be_visible()


def test_profile_menu_shows_salutation(
    page: Page,
    client_url: str,
    existing_account
):
    """קריטריון 3: מוצגת לשון הפנייה שנבחרה בהרשמה."""

    login(
        page,
        client_url,
        existing_account["username"],
        existing_account["password"]
    )

    expect_main_screen(page)
    open_user_menu(page)

    expect(page.get_by_text("לשון נקבה")).to_be_visible()


def test_profile_of_another_user_is_forbidden(
    page: Page,
    existing_account,
    second_account
):
    """קריטריון 5 של סיפור 90 וקריטריון 6 של סיפור 88.

    גם כאשר שולחים לשרת את המזהה של חשבון אחר, הזהות נקבעת לפי
    הטוקן בלבד, והבקשה נדחית בשגיאת הרשאה.
    """

    headers = {
        "Authorization": f"Bearer {existing_account['access_token']}"
    }

    # הפרופיל של עצמי נגיש
    own_profile = page.request.get(
        f"{API_URL}/api/users/{existing_account['id']}",
        headers=headers
    )

    assert own_profile.status == 200
    assert own_profile.json()["email"] == existing_account["email"]

    # הפרופיל של משתמשת אחרת נדחה
    other_profile = page.request.get(
        f"{API_URL}/api/users/{second_account['id']}",
        headers=headers
    )

    assert other_profile.status == 403


def test_profile_requires_authentication(page: Page, existing_account):
    """דרישת אבטחה: אין גישה לפרופיל ללא טוקן תקין."""

    without_token = page.request.get(f"{API_URL}/api/users/me")

    assert without_token.status == 401

    with_fake_token = page.request.get(
        f"{API_URL}/api/users/me",
        headers={"Authorization": "Bearer not.a.real.token"}
    )

    assert with_fake_token.status == 401
