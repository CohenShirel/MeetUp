"""US 114 – הקבוצות שאני חברה בהן, לבחירת קבוצות בטופס יצירת אירוע.

נתיב נפרד מ-routers/groups.py (Epic 83), כדי לא להתנגש בנתיבים
‎/api/groups/{group_id} ו-‎/api/users/{user_id}/groups שם.
"""

from fastapi import APIRouter, Depends, HTTPException

import group_repository
from errors import DatabaseError
from models import GroupSummary
from security import get_current_user


router = APIRouter(prefix="/api/me", tags=["groups"])


def list_groups_of_user(user_id: str) -> list[GroupSummary]:
    """מחזיר את הקבוצות שהמשתמשת חברה בהן, עם התפקיד שלה בכל אחת."""

    memberships = group_repository.list_memberships(user_id)
    roles = {str(row["group_id"]): row["role"] for row in memberships}
    groups = group_repository.find_by_ids(list(roles))

    return [
        GroupSummary(
            id=str(group["id"]),
            name=group["name"],
            role=roles[str(group["id"])]
        )
        for group in groups
    ]


# US 114 – הקבוצות שאני חברה בהן (קריטריון קבלה 1: רק בהן אפשר ליצור אירוע)
@router.get("/groups", response_model=list[GroupSummary])
def list_my_groups(current_user: dict = Depends(get_current_user)):
    """מחזיר את הקבוצות שהמשתמשת המחוברת חברה בהן, כמנהלת או כחברה."""

    try:
        return list_groups_of_user(current_user["id"])

    except DatabaseError as error:
        raise HTTPException(
            status_code=500,
            detail="טעינת הקבוצות נכשלה"
        ) from error
