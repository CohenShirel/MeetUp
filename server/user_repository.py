"""כל הפניות לטבלת המשתמשים בבסיס הנתונים."""

from typing import Optional

import database
from errors import DatabaseError


# העמודות שמותר להחזיר מבסיס הנתונים
USER_COLUMNS = "id, full_name, email, salutation, created_at"


def normalize_email(email: str) -> str:
    """מנרמל כתובת מייל כדי שההשוואה תהיה אחידה."""

    return str(email).strip().lower()


def normalize_name(full_name: str) -> str:
    """מנרמל שם מלא: רווחים מיותרים ואותיות גדולות אינם משנים."""

    return " ".join(str(full_name).split()).casefold()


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

    return result.data[0]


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

    return result.data[0]


def create_user(full_name: str, email: str, salutation: str) -> dict:
    """יוצר חשבון משתמשת חדש ומחזיר את פרטיו."""

    new_user = {
        "full_name": " ".join(str(full_name).split()),
        "email": normalize_email(email),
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
