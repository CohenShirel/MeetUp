"""פניות לטבלאות הקבוצות שאירועים צריכים (US 114, אירוע קבוצתי).

יצירת קבוצה והזמנה אליה הן חלק מ-Epic 83 (routers/groups.py).
כאן רק קריאה: באילו קבוצות המשתמשת חברה, ופרטי קבוצות לפי מזהה.
"""

import database
from errors import DatabaseError


GROUP_COLUMNS = "id, name"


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


def list_owned_ids(user_id: str) -> list[str]:
    """מחזיר את מזהי הקבוצות שהמשתמשת יצרה."""

    try:
        result = (
            database.get_client()
            .table("groups")
            .select("id")
            .eq("owner_id", str(user_id))
            .execute()
        )

    except Exception as error:
        print(f"Failed to list owned groups: {error}")

        raise DatabaseError("list_owned_ids failed") from error

    return [str(row["id"]) for row in (result.data or [])]


def roles_by_group(user_id: str) -> dict[str, str]:
    """US 114 – הקבוצות שהמשתמשת שייכת אליהן, והתפקיד שלה בכל אחת.

    יצירת קבוצה (US 97) שומרת רק את owner_id ולא מוסיפה שורה ל-group_members,
    ולכן בעלת הקבוצה נחשבת כאן לחברה בה, בתפקיד מנהלת.
    """

    roles = {
        str(row["group_id"]): row.get("role") or "member"
        for row in list_memberships(user_id)
    }

    for group_id in list_owned_ids(user_id):
        roles[group_id] = "admin"

    return roles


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
