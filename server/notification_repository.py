"""כל הפניות לטבלת ההתראות (notifications).

US 168 – שמירת התראה, רשימת ההתראות שלי וסימון כולן כנקראו.
US 169 – סימון התראה אחת כנקראה.
"""

from typing import Optional

import database
from errors import DatabaseError


# העמודות שמותר להחזיר מבסיס הנתונים
NOTIFICATION_COLUMNS = "id, type, message, target_id, is_read, created_at"

# קוד השגיאה של Postgres להפרת unique
UNIQUE_VIOLATION = "23505"


def notify(
    user_id: str,
    type: str,
    message: str,
    target_id: Optional[str] = None
) -> None:
    """שומר התראה חדשה למשתמשת. נקראת מנתיבים אחרים, אחרי הפעולה הראשית.

    type הוא אחד מהערכים של models.NotificationType.
    כישלון נרשם ללוג בלבד ואינו נזרק, כדי שהתראה שלא נשמרה
    לא תכשיל את הפעולה הראשית (למשל שליחת בקשת חברות).
    """

    try:
        (
            database.get_client()
            .table("notifications")
            .insert({
                "user_id": str(user_id),
                "type": type,
                "message": message,
                "target_id": None if target_id is None else str(target_id),
                "is_read": False
            })
            .execute()
        )

    except Exception as error:
        # תזכורת לאותו אירוע כבר נשמרה בטעינה מקבילה: אין מה לתקן
        if getattr(error, "code", None) == UNIQUE_VIOLATION:
            return

        print(f"Failed to create notification: {error}")


def list_for_user(user_id: str) -> list[dict]:
    """כל ההתראות של המשתמשת, מהחדשה לישנה."""

    try:
        result = (
            database.get_client()
            .table("notifications")
            .select(NOTIFICATION_COLUMNS)
            .eq("user_id", str(user_id))
            .order("created_at", desc=True)
            .execute()
        )

    except Exception as error:
        print(f"Failed to list notifications: {error}")

        raise DatabaseError("list_for_user failed") from error

    return result.data or []


def mark_all_read(user_id: str) -> None:
    """מסמן כנקראו את כל ההתראות של המשתמשת שעוד לא נקראו."""

    try:
        (
            database.get_client()
            .table("notifications")
            .update({"is_read": True})
            .eq("user_id", str(user_id))
            .eq("is_read", False)
            .execute()
        )

    except Exception as error:
        print(f"Failed to mark notifications as read: {error}")

        raise DatabaseError("mark_all_read failed") from error


def mark_read(notification_id: str, user_id: str) -> bool:
    """US 169 – מסמן התראה אחת כנקראה.

    העדכון מוגבל להתראות של המשתמשת המחוברת, ולכן מזהה של התראה
    של משתמשת אחרת אינו מעדכן דבר ומחזיר False.
    """

    try:
        result = (
            database.get_client()
            .table("notifications")
            .update({"is_read": True})
            .eq("id", str(notification_id))
            .eq("user_id", str(user_id))
            .execute()
        )

    except Exception as error:
        print(f"Failed to mark a notification as read: {error}")

        raise DatabaseError("mark_read failed") from error

    return bool(result.data)


def unread_count(user_id: str) -> int:
    """US 169 – מספר ההתראות שלי שעדיין לא נקראו."""

    try:
        result = (
            database.get_client()
            .table("notifications")
            .select("id")
            .eq("user_id", str(user_id))
            .eq("is_read", False)
            .execute()
        )

    except Exception as error:
        print(f"Failed to count unread notifications: {error}")

        raise DatabaseError("unread_count failed") from error

    return len(result.data or [])
