"""פניות לטבלאות הקבוצות שאירועים צריכים (US 114, אירוע קבוצתי).

יצירת קבוצה והזמנה אליה הן חלק מ-Epic 83 (routers/groups.py).
כאן רק קריאה: באילו קבוצות המשתמשת חברה, ופרטי קבוצות לפי מזהה.
"""

import database
from errors import DatabaseError


GROUP_COLUMNS = "id, name, created_by, created_at"


def list_memberships(user_id: str) -> list[dict]:
    """מחזיר את רשומות החברות של המשתמשת: מזהה קבוצה ותפקיד."""

    try:
        result = (
            database.get_client()
            .table("group_members")
            .select("group_id, role")
            .eq("user_id", str(user_id))
            .execute()
        )

    except Exception as error:
        print(f"Failed to list group memberships: {error}")

        raise DatabaseError("list_memberships failed") from error

    return result.data or []


def find_by_ids(group_ids: list[str]) -> list[dict]:
    """מחזיר את הקבוצות לפי רשימת מזהים."""

    if not group_ids:
        return []

    try:
        result = (
            database.get_client()
            .table("groups")
            .select(GROUP_COLUMNS)
            .in_("id", [str(group_id) for group_id in group_ids])
            .order("name")
            .execute()
        )

    except Exception as error:
        print(f"Failed to find groups by ids: {error}")

        raise DatabaseError("find_by_ids failed") from error

    return result.data or []
