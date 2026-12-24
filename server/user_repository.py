"""כל הפניות לטבלת המשתמשים בבסיס הנתונים."""

from typing import Optional

import database
from errors import DatabaseError


# העמודות שמותר להחזיר מבסיס הנתונים
USER_COLUMNS = "id, full_name, username, email, salutation, created_at"
CREDENTIAL_COLUMNS = (
    "id, full_name, username, email, salutation, created_at, password_hash"
)


def normalize_email(email: str) -> str:
    """מנרמל כתובת מייל כדי שההשוואה תהיה אחידה."""

    return str(email).strip().lower()


def normalize_username(username: str) -> str:
    """שם המשתמש מושווה ללא תלות באותיות גדולות או קטנות."""

    return str(username).strip().lower()


def normalize_name(full_name: str) -> str:
    """מנרמל שם מלא: רווחים מיותרים ואותיות גדולות אינם משנים."""

    return " ".join(str(full_name).split()).casefold()


def _with_display_name(user: dict) -> dict:
    """משלים שם תצוגה לחשבון ישן שנשמר בלי שם מלא.

    השם המלא הוא שדה חובה בתשובות השרת, ולכן בלעדיו הבקשה נכשלת.
    במקומו מוצג שם המשתמש, ואם גם הוא חסר, החלק שלפני ה-@ במייל.
    """

    if not (user.get("full_name") or "").strip():
        user["full_name"] = (
            user.get("username") or str(user["email"]).split("@")[0]
        )

    return user


def find_by_email(email: str) -> Optional[dict]:
    """מאתר משתמשת לפי כתובת המייל שלה."""

    try:
        result = (
            database.get_client()
            .table("users")
            .select(USER_COLUMNS)
            .eq("email", normalize_email(email))
            .limit(1)
            .execute()
        )

    except Exception as error:
        print(f"Failed to find user by email: {error}")

        raise DatabaseError("find_by_email failed") from error

    if not result.data:
        return None

    return _with_display_name(result.data[0])


def find_by_id(user_id: str) -> Optional[dict]:
    """מאתר משתמשת לפי המזהה שלה."""

    try:
        result = (
            database.get_client()
            .table("users")
            .select(USER_COLUMNS)
            .eq("id", user_id)
            .limit(1)
            .execute()
        )

    except Exception as error:
        print(f"Failed to find user by id: {error}")

        raise DatabaseError("find_by_id failed") from error

    if not result.data:
        return None

    return _with_display_name(result.data[0])


def find_by_username(username: str) -> Optional[dict]:
    """מאתר משתמשת לפי שם המשתמש שלה, כולל הסיסמה המוצפנת."""

    try:
        result = (
            database.get_client()
            .table("users")
            .select(CREDENTIAL_COLUMNS)
            .eq("username", normalize_username(username))
            .limit(1)
            .execute()
        )

    except Exception as error:
        print(f"Failed to find user by username: {error}")

        raise DatabaseError("find_by_username failed") from error

    if not result.data:
        return None

    return _with_display_name(result.data[0])


def create_user(
    full_name: str,
    username: str,
    email: str,
    password_hash: str,
    salutation: str
) -> dict:
    """יוצר חשבון משתמשת חדש ומחזיר את פרטיו."""

    new_user = {
        "full_name": " ".join(str(full_name).split()),
        "username": normalize_username(username),
        "email": normalize_email(email),
        "password_hash": password_hash,
        "salutation": salutation
    }

    try:
        result = (
            database.get_client()
            .table("users")
            .insert(new_user)
            .execute()
        )

    except Exception as error:
        print(f"Failed to create user: {error}")

        raise DatabaseError("create_user failed") from error

    if result.data:
        return result.data[0]

    return new_user


def update_salutation(user_id: str, salutation: str) -> Optional[dict]:
    """US 91 – שומר את לשון הפנייה שנבחרה ומחזיר את הפרופיל המעודכן."""

    try:
        result = (
            database.get_client()
            .table("users")
            .update({"salutation": salutation})
            .eq("id", user_id)
            .execute()
        )

    except Exception as error:
        print(f"Failed to update salutation: {error}")

        raise DatabaseError("update_salutation failed") from error

    if not result.data:
        return None

    return _with_display_name(result.data[0])
