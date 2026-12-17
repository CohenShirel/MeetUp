"""כל הפניות לטבלת ההזמנות לאירוע (event_invitations).

US 121 – הזמנה, US 125 – אישור, US 126 – מי שאישרה מקבלת גישה.
"""

from datetime import datetime, timezone
from typing import Optional

import database
from errors import DatabaseError


# העמודות שמותר להחזיר מבסיס הנתונים
INVITATION_COLUMNS = (
    "id, event_id, user_id, invited_by, status, created_at, responded_at"
)

# קוד השגיאה של Postgres להפרת unique
UNIQUE_VIOLATION = "23505"


class DuplicateInvitationError(Exception):
    """נזרקת כשההזמנה כבר קיימת (event_id, user_id)."""


def create_invitation(event_id: str, user_id: str, invited_by: str) -> dict:
    """US 121 – יוצר הזמנה חדשה במצב "ממתינה"."""

    new_invitation = {
        "event_id": str(event_id),
        "user_id": str(user_id),
        "invited_by": str(invited_by),
        "status": "pending"
    }

    try:
        result = (
            database.get_client()
            .table("event_invitations")
            .insert(new_invitation)
            .execute()
        )

    except Exception as error:
        # שתי בקשות במקביל: ה-unique ב-DB חוסם את השנייה (קוד 23505)
        if getattr(error, "code", None) == UNIQUE_VIOLATION:
            raise DuplicateInvitationError("invitation already exists") from error

        print(f"Failed to create invitation: {error}")

        raise DatabaseError("create_invitation failed") from error

    if result.data:
        return result.data[0]

    return new_invitation


def find(event_id: str, user_id: str) -> Optional[dict]:
    """מאתר את ההזמנה של משתמשת מסוימת לאירוע מסוים."""

    try:
        result = (
            database.get_client()
            .table("event_invitations")
            .select(INVITATION_COLUMNS)
            .eq("event_id", str(event_id))
            .eq("user_id", str(user_id))
            .limit(1)
            .execute()
        )

    except Exception as error:
        print(f"Failed to find invitation: {error}")

        raise DatabaseError("find failed") from error

    if not result.data:
        return None

    return result.data[0]


def list_by_event(event_id: str) -> list[dict]:
    """US 121 – כל ההזמנות לאירוע, לפי סדר ההזמנה."""

    try:
        result = (
            database.get_client()
            .table("event_invitations")
            .select(INVITATION_COLUMNS)
            .eq("event_id", str(event_id))
            .order("created_at")
            .execute()
        )

    except Exception as error:
        print(f"Failed to list invitations by event: {error}")

        raise DatabaseError("list_by_event failed") from error

    return result.data or []


def list_accepted_event_ids(user_id: str) -> list[str]:
    """US 126 – מזהי האירועים שהמשתמשת אישרה את ההזמנה אליהם."""

    try:
        result = (
            database.get_client()
            .table("event_invitations")
            .select("event_id")
            .eq("user_id", str(user_id))
            .eq("status", "accepted")
            .execute()
        )

    except Exception as error:
        print(f"Failed to list accepted invitations: {error}")

        raise DatabaseError("list_accepted_event_ids failed") from error

    return [str(row["event_id"]) for row in (result.data or [])]


def list_pending_for_user(user_id: str) -> list[dict]:
    """US 125 – ההזמנות של המשתמשת שעוד ממתינות לאישור, מהחדשה לישנה."""

    try:
        result = (
            database.get_client()
            .table("event_invitations")
            .select(INVITATION_COLUMNS)
            .eq("user_id", str(user_id))
            .eq("status", "pending")
            .order("created_at", desc=True)
            .execute()
        )

    except Exception as error:
        print(f"Failed to list pending invitations: {error}")

        raise DatabaseError("list_pending_for_user failed") from error

    return result.data or []


def accept(invitation_id: str) -> None:
    """US 125 – מעדכן את ההזמנה למצב "אושרה"."""

    try:
        (
            database.get_client()
            .table("event_invitations")
            .update({
                "status": "accepted",
                "responded_at": datetime.now(timezone.utc).isoformat()
            })
            .eq("id", str(invitation_id))
            .execute()
        )

    except Exception as error:
        print(f"Failed to accept invitation: {error}")

        raise DatabaseError("accept failed") from error
