"""כל הפניות לטבלת האירועים בבסיס הנתונים."""

from typing import Optional

import database
from errors import DatabaseError


# העמודות שמותר להחזיר מבסיס הנתונים
EVENT_COLUMNS = (
    "id, name, description, organizer_id, status, created_at, updated_at"
)


def create_event(name: str, description: str, organizer_id: str) -> dict:
    """יוצר אירוע חדש שהמשתמשת שיצרה אותו היא המארגנת שלו."""

    new_event = {
        "name": name,
        "description": description,
        "organizer_id": str(organizer_id),
        "status": "active"
    }

    try:
        result = (
            database.get_client()
            .table("events")
            .insert(new_event)
            .execute()
        )

    except Exception as error:
        print(f"Failed to create event: {error}")

        raise DatabaseError("create_event failed") from error

    # בלי השורה שנשמרה אין לנו id, ואי אפשר להחזיר אירוע תקין
    if not result.data:
        raise DatabaseError("create_event returned no row")

    return result.data[0]


def find_by_id(event_id: str) -> Optional[dict]:
    """מאתר אירוע לפי המזהה שלו."""

    try:
        result = (
            database.get_client()
            .table("events")
            .select(EVENT_COLUMNS)
            .eq("id", str(event_id))
            .limit(1)
            .execute()
        )

    except Exception as error:
        print(f"Failed to find event by id: {error}")

        raise DatabaseError("find_by_id failed") from error

    if not result.data:
        return None

    return result.data[0]


def list_by_organizer(organizer_id: str) -> list[dict]:
    """מחזיר את האירועים שהמשתמשת מארגנת, מהחדש לישן."""

    try:
        result = (
            database.get_client()
            .table("events")
            .select(EVENT_COLUMNS)
            .eq("organizer_id", str(organizer_id))
            .order("created_at", desc=True)
            .execute()
        )

    except Exception as error:
        print(f"Failed to list events by organizer: {error}")

        raise DatabaseError("list_by_organizer failed") from error

    return result.data or []
