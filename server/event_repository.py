"""כל הפניות לטבלת האירועים בבסיס הנתונים."""

from datetime import datetime, timezone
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


def link_groups(event_id: str, group_ids: list[str]) -> None:
    """US 114 – שומר את שיוך האירוע לקבוצות שנבחרו."""

    if not group_ids:
        return

    links = [
        {"event_id": str(event_id), "group_id": str(group_id)}
        for group_id in group_ids
    ]

    try:
        database.get_client().table("event_groups").insert(links).execute()

    except Exception as error:
        print(f"Failed to link event to groups: {error}")

        raise DatabaseError("link_groups failed") from error


def list_group_ids(event_id: str) -> list[str]:
    """US 114 – מחזיר את מזהי הקבוצות שהאירוע משויך אליהן."""

    try:
        result = (
            database.get_client()
            .table("event_groups")
            .select("group_id")
            .eq("event_id", str(event_id))
            .execute()
        )

    except Exception as error:
        print(f"Failed to list event groups: {error}")

        raise DatabaseError("list_group_ids failed") from error

    return [str(row["group_id"]) for row in (result.data or [])]


def delete_event(event_id: str) -> None:
    """מוחק את האירוע. השיוך לקבוצות נמחק איתו (on delete cascade).

    US 114: משמש לניקוי אירוע שהשיוך שלו לקבוצות נכשל. US 117 ישתמש בו למחיקה.
    """

    try:
        (
            database.get_client()
            .table("events")
            .delete()
            .eq("id", str(event_id))
            .execute()
        )

    except Exception as error:
        print(f"Failed to delete event: {error}")

        raise DatabaseError("delete_event failed") from error


def update_event(event_id: str, changes: dict) -> Optional[dict]:
    """US 115 – מעדכן את פרטי האירוע ומחזיר את האירוע המעודכן."""

    values = dict(changes)
    values["updated_at"] = datetime.now(timezone.utc).isoformat()

    try:
        result = (
            database.get_client()
            .table("events")
            .update(values)
            .eq("id", str(event_id))
            .execute()
        )

    except Exception as error:
        print(f"Failed to update event: {error}")

        raise DatabaseError("update_event failed") from error

    if not result.data:
        return None

    return result.data[0]


def list_by_ids(event_ids: list[str]) -> list[dict]:
    """US 126 – מחזיר אירועים לפי רשימת מזהים, מהחדש לישן."""

    if not event_ids:
        return []

    try:
        result = (
            database.get_client()
            .table("events")
            .select(EVENT_COLUMNS)
            .in_("id", [str(event_id) for event_id in event_ids])
            .order("created_at", desc=True)
            .execute()
        )

    except Exception as error:
        print(f"Failed to list events by ids: {error}")

        raise DatabaseError("list_by_ids failed") from error

    return result.data or []
