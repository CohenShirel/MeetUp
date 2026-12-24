"""כל הפניות לטבלת האירועים בבסיס הנתונים."""

from datetime import datetime, timezone
from typing import Optional

import database
from errors import DatabaseError


EVENT_COLUMNS = (
    "id, name, description, organizer_id, status, "
    "location, location_tbd, date_mode, fixed_datetime, poll_deadline, "
    "created_at, updated_at"
)

ALLOWED_EVENT_UPDATE_FIELDS = {
    "name",
    "description",
    "location",
    "location_tbd",
    "date_mode",
    "fixed_datetime",
    "poll_deadline",
}


def create_event(
    name: str,
    description: str,
    organizer_id: str,
    location: Optional[str] = None,
    location_tbd: bool = False,
    date_mode: str = "fixed",
    fixed_datetime: Optional[str] = None,
    poll_deadline: Optional[str] = None,
) -> dict:
    """יוצר אירוע חדש שהמשתמשת שיצרה אותו היא המארגנת שלו."""

    new_event = {
        "name": name,
        "description": description,
        "organizer_id": str(organizer_id),
        "status": "active",
        "location": None if location_tbd else location,
        "location_tbd": location_tbd,
        "date_mode": date_mode,
        "fixed_datetime": fixed_datetime,
        "poll_deadline": poll_deadline,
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

    return result.data[0] if result.data else None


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


def replace_date_options(event_id: str, options: list[str]) -> None:
    """US 181 – מחליף את אפשרויות המועד לסקר של האירוע."""

    try:
        client = database.get_client()
        client.table("event_date_options").delete().eq(
            "event_id", str(event_id)
        ).execute()

        if options:
            rows = [
                {"event_id": str(event_id), "option_datetime": opt}
                for opt in options
            ]
            client.table("event_date_options").insert(rows).execute()
    except Exception as error:
        print(f"Failed to replace date options: {error}")
        raise DatabaseError("replace_date_options failed") from error


def list_date_options(event_id: str) -> list[str]:
    """US 181 – מחזיר את אפשרויות המועד לסקר."""

    try:
        result = (
            database.get_client()
            .table("event_date_options")
            .select("option_datetime")
            .eq("event_id", str(event_id))
            .order("option_datetime")
            .execute()
        )
    except Exception as error:
        print(f"Failed to list date options: {error}")
        raise DatabaseError("list_date_options failed") from error

    return [str(row["option_datetime"]) for row in (result.data or [])]


def delete_event(event_id: str) -> None:
    """מוחק את האירוע."""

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
    """US 115 / US 118 / US 119 / US 178 – מעדכן שדות מותרים באירוע פעיל."""

    safe_changes = {
        key: value
        for key, value in changes.items()
        if key in ALLOWED_EVENT_UPDATE_FIELDS
    }
    if not safe_changes:
        return None

    values = dict(safe_changes)
    values["updated_at"] = datetime.now(timezone.utc).isoformat()

    try:
        result = (
            database.get_client()
            .table("events")
            .update(values)
            .eq("id", str(event_id))
            .eq("status", "active")
            .execute()
        )
    except Exception as error:
        print(f"Failed to update event: {error}")
        raise DatabaseError("update_event failed") from error

    return result.data[0] if result.data else None


def list_by_ids(event_ids: list[str]) -> list[dict]:
    """US 125 – מחזיר אירועים לפי רשימת מזהים, מהחדש לישן."""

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