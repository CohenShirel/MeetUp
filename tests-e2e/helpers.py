"""פעולות חוזרות במסכי המערכת."""

from playwright.sync_api import Page, expect


def open_registration(page: Page, client_url: str) -> None:
    """פותח את מסך ההרשמה."""

    page.goto(client_url)
    page.get_by_role("button", name="הרשמה חדשה").first.click()


def open_login(page: Page, client_url: str) -> None:
    """פותח את מסך הכניסה."""

    page.goto(client_url)
    page.get_by_role("button", name="כניסה לחשבון").first.click()


def fill_registration(page: Page, account: dict) -> None:
    """ממלא את טופס ההרשמה בפרטי החשבון."""

    page.locator("#full-name").fill(account["full_name"])
    page.locator("#username").fill(account["username"])

    salutation_label = (
        "גבר (לשון זכר)"
        if account["salutation"] == "male"
        else "אישה (לשון נקבה)"
    )

    page.get_by_role("button", name=salutation_label).click()

    page.locator("#email").fill(account["email"])
    page.locator("#password").fill(account["password"])


def register(page: Page, client_url: str, account: dict) -> None:
    """מבצע הרשמה מלאה דרך הממשק."""

    open_registration(page, client_url)
    fill_registration(page, account)
    page.get_by_role("button", name="הרשמה והמשך").click()


def login(page: Page, client_url: str, username: str, password: str) -> None:
    """מבצע כניסה דרך הממשק, בשם משתמש ובסיסמה."""

    open_login(page, client_url)
    page.locator("#username").fill(username)
    page.locator("#password").fill(password)
    page.get_by_role("button", name="כניסה למערכת").click()


def expect_main_screen(page: Page) -> None:
    """מוודא שהמסך הראשי נטען לאחר כניסה מוצלחת."""

    expect(
        page.get_by_role("heading", name="חיפוש משתמשים לפי דוא\"ל")
    ).to_be_visible(timeout=15000)


def open_user_menu(page: Page) -> None:
    """פותח את תפריט המשתמשת שבראש העמוד."""

    page.locator("header button").last.click()
