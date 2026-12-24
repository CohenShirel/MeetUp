"""סיפור משתמש 92 – חיפוש משתמשים."""

from playwright.sync_api import Page, expect

from helpers import expect_main_screen, login


def _search_for(page: Page, email: str) -> None:
    """מזין כתובת דוא\"ל במסך החיפוש ושולח."""

    page.locator("#search-email").fill(email)
    page.get_by_role("button", name="חיפוש משתמשת").click()


def test_search_finds_existing_user(
    page: Page,
    client_url: str,
    existing_account,
    second_account
):
    """קריטריונים 1 ו-2: המשתמשת המתאימה מוצגת כאשר נמצא חשבון."""

    login(
        page,
        client_url,
        existing_account["username"],
        existing_account["password"]
    )

    expect_main_screen(page)
    _search_for(page, second_account["email"])

    expect(page.get_by_text("נמצאה משתמשת מתאימה")).to_be_visible()
    expect(page.get_by_text(second_account["full_name"])).to_be_visible()


def test_search_shows_message_when_not_found(
    page: Page,
    client_url: str,
    existing_account
):
    """קריטריון 3: מוצגת הודעה מתאימה כאשר לא נמצאה משתמשת."""

    login(
        page,
        client_url,
        existing_account["username"],
        existing_account["password"]
    )

    expect_main_screen(page)
    _search_for(page, "nobody-at-all@example.com")

    expect(page.get_by_text("לא נמצאה משתמשת")).to_be_visible()


def test_search_rejects_own_account(
    page: Page,
    client_url: str,
    existing_account
):
    """קריטריון 4: לא ניתן לחפש את החשבון של עצמי."""

    login(
        page,
        client_url,
        existing_account["username"],
        existing_account["password"]
    )

    expect_main_screen(page)
    _search_for(page, existing_account["email"])

    expect(page.get_by_text("לא ניתן לחפש את החשבון שלך")).to_be_visible()
