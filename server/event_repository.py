"""כל הפניות לטבלת האירועים בבסיס הנתונים."""

import re
from datetime import datetime, timezone
from typing import Optional

import database
from errors import DatabaseError


EVENT_COLUMNS = (
    "id, name, description, organizer_id, status, "
    "location, location_tbd, date_mode, fixed_datetime, poll_deadline, "
    "poll_closed_at, created_at, updated_at"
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


def parse_iso_datetime(value: str) -> datetime:
    """מפרש מחרוזת ISO ל-UTC (מותאם גם ל-Python 3.10 מול פורמט Supabase)."""

    normalized = value.strip()
    if normalized.endswith(("Z", "z")):
        normalized = normalized[:-1] + "+00:00"
    if re.search(r"[+-]\d{2}$", normalized):
        normalized += ":00"
    normalized = re.sub(
        r"\.(\d+)(?=[+-]\d{2}:\d{2}|$)",
        lambda m: "." + m.group(1)[:6].ljust(6, "0"),
        normalized,
    )
    parsed = datetime.fromisoformat(normalized)
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    return parsed.astimezone(timezone.utc)


def _normalize_datetime_key(value: str) -> str:
    """מנרמל מחרוזת תאריך-שעה ל-UTC ISO לצורך השוואה עקבית."""

    try:
        return parse_iso_datetime(value).isoformat()
    except ValueError:
        return value.strip()


def replace_date_options(event_id: str, options: list[str]) -> None:
    """US 181 / US 179 – מעדכן מועדים בלי למחוק מועדים שלא השתנו (כדי לשמר הצבעות)."""

    try:
        client = database.get_client()
        existing_result = (
            client.table("event_date_options")
            .select("id, option_datetime")
            .eq("event_id", str(event_id))
            .execute()
        )
        existing_rows = existing_result.data or []

        desired_by_key: dict[str, str] = {}
        for opt in options:
            cleaned = opt.strip()
            if not cleaned:
                continue
            key = _normalize_datetime_key(cleaned)
            if key not in desired_by_key:
                desired_by_key[key] = cleaned

        kept_keys: set[str] = set()
        ids_to_delete: list[str] = []
        for row in existing_rows:
            key = _normalize_datetime_key(str(row["option_datetime"]))
            if key in desired_by_key and key not in kept_keys:
                kept_keys.add(key)
            else:
                ids_to_delete.append(str(row["id"]))

        rows_to_insert = [
            {"event_id": str(event_id), "option_datetime": raw_value}
            for key, raw_value in desired_by_key.items()
            if key not in kept_keys
        ]
        if rows_to_insert:
            client.table("event_date_options").insert(rows_to_insert).execute()

        for option_id in ids_to_delete:
            (
                client.table("event_date_options")
                .delete()
                .eq("event_id", str(event_id))
                .eq("id", option_id)
                .execute()
            )
    except Exception as error:
        print(f"Failed to replace date options: {error}")
        raise DatabaseError("replace_date_options failed") from error


def list_date_option_rows(event_id: str) -> list[dict]:
    """US 179 / US 181 – מחזיר את אפשרויות המועד כולל המזהים שלהן."""

    try:
        result = (
            database.get_client()
            .table("event_date_options")
            .select("id, option_datetime")
            .eq("event_id", str(event_id))
            .order("option_datetime")
            .execute()
        )
    except Exception as error:
        print(f"Failed to list date options: {error}")
        raise DatabaseError("list_date_option_rows failed") from error

    return [
        {
            "id": str(row["id"]),
            "option_datetime": str(row["option_datetime"]),
        }
        for row in (result.data or [])
    ]


def list_date_options(event_id: str) -> list[str]:
    """US 181 – מחזיר את אפשרויות המועד לסקר."""

    return [row["option_datetime"] for row in list_date_option_rows(event_id)]


def add_date_option(event_id: str, option_datetime: datetime) -> None:
    """US 182 – מוסיף מועד אחד לסקר. המועדים וההצבעות הקיימים לא משתנים."""

    try:
        (
            database.get_client()
            .table("event_date_options")
            .insert({
                "event_id": str(event_id),
                "option_datetime": option_datetime.isoformat(),
            })
            .execute()
        )
    except Exception as error:
        print(f"Failed to add date option: {error}")
        raise DatabaseError("add_date_option failed") from error


def list_votes(event_id: str) -> list[dict]:
    """US 179 – מחזיר את כל ההצבעות לאירוע."""

    try:
        result = (
            database.get_client()
            .table("event_date_votes")
            .select("option_id, user_id")
            .eq("event_id", str(event_id))
            .execute()
        )
    except Exception as error:
        print(f"Failed to list date votes: {error}")
        raise DatabaseError("list_votes failed") from error

    return [
        {
            "option_id": str(row["option_id"]),
            "user_id": str(row["user_id"]),
        }
        for row in (result.data or [])
    ]

def list_user_names(user_ids: list[str]) -> dict[str, str]:
    """US 180 – מחזיר מיפוי בין מזהה משתמשת לשם המלא שלה."""

    unique_ids = list(dict.fromkeys(str(uid) for uid in user_ids if uid))
    if not unique_ids:
        return {}

    try:
        result = (
            database.get_client()
            .table("users")
            .select("id, full_name")
            .in_("id", unique_ids)
            .execute()
        )
    except Exception as error:
        print(f"Failed to list user names: {error}")
        raise DatabaseError("list_user_names failed") from error

    return {
        str(row["id"]): str(row["full_name"])
        for row in (result.data or [])
        if row.get("full_name")
    }

def replace_user_votes(
    event_id: str, user_id: str, option_ids: list[str]
) -> None:
    """US 179 – מעדכן את בחירות המשתמשת: מוסיף חדשות ומסיר רק את מה שבוטל."""

    event_key = str(event_id)
    user_key = str(user_id)
    desired = list(dict.fromkeys(str(oid) for oid in option_ids))
    desired_set = set(desired)

    try:
        client = database.get_client()
        existing_result = (
            client.table("event_date_votes")
            .select("option_id")
            .eq("event_id", event_key)
            .eq("user_id", user_key)
            .execute()
        )
        existing_ids = {
            str(row["option_id"]) for row in (existing_result.data or [])
        }

        rows_to_insert = [
            {
                "event_id": event_key,
                "option_id": oid,
                "user_id": user_key,
            }
            for oid in desired
            if oid not in existing_ids
        ]
        if rows_to_insert:
            client.table("event_date_votes").insert(rows_to_insert).execute()

        ids_to_delete = [oid for oid in existing_ids if oid not in desired_set]
        for oid in ids_to_delete:
            (
                client.table("event_date_votes")
                .delete()
                .eq("event_id", event_key)
                .eq("user_id", user_key)
                .eq("option_id", oid)
                .execute()
            )
    except Exception as error:
        print(f"Failed to replace user votes: {error}")
        raise DatabaseError("replace_user_votes failed") from error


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


def close_poll(event_id: str, final_datetime: str) -> Optional[dict]:
    """US 182 – שומר את המועד הסופי וסוגר את הסקר, או מחזיר None אם כבר נסגר.

    העדכון מותנה בסקר פתוח ובאירוע פעיל, ולכן מבין שתי בקשות במקביל
    רק הראשונה קובעת את המועד.
    """

    now = datetime.now(timezone.utc).isoformat()

    try:
        result = (
            database.get_client()
            .table("events")
            .update({
                "fixed_datetime": final_datetime,
                "poll_closed_at": now,
                "updated_at": now,
            })
            .eq("id", str(event_id))
            .eq("status", "active")
            .is_("poll_closed_at", None)
            .execute()
        )
    except Exception as error:
        print(f"Failed to close poll: {error}")
        raise DatabaseError("close_poll failed") from error

    return result.data[0] if result.data else None


def cancel_event(event_id: str) -> Optional[dict]:
    """US 116 – מעביר אירוע פעיל למצב "מבוטל", או מחזיר None אם כבר בוטל.

    העדכון מותנה במצב הנוכחי, ולכן משתי בקשות במקביל רק אחת מצליחה.
    """

    try:
        result = (
            database.get_client()
            .table("events")
            .update({
                "status": "cancelled",
                "updated_at": datetime.now(timezone.utc).isoformat(),
            })
            .eq("id", str(event_id))
            .eq("status", "active")
            .execute()
        )
    except Exception as error:
        print(f"Failed to cancel event: {error}")
        raise DatabaseError("cancel_event failed") from error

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