"""נתיבי הקבוצות: יצירה, רשימה, פרטים והזמנת חברים.

US 191 – כל נתיב כאן דורש טוקן תקף, וזהות המשתמשת נקבעת לפי הטוקן בלבד.
המזהים שנשלחים בגוף הבקשה או בכתובת נבדקים מול הטוקן, ואם הם אינם
תואמים הבקשה נדחית. כך לא ניתן לפעול בשם משתמשת אחרת.
"""

from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, status

import database
from models import GroupCreate, GroupInvite
from security import get_current_user

router = APIRouter(prefix="/api", tags=["groups"])


def _reject_other_identity(
    claimed_id: Optional[str],
    current_user: dict,
    message: str
) -> None:
    """דוחה בקשה שמנסה לפעול בשם משתמשת אחרת."""

    if claimed_id is None:
        return

    if str(claimed_id) != str(current_user["id"]):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=message
        )


@router.post("/groups", status_code=status.HTTP_201_CREATED)
def create_group(
    group: GroupCreate,
    current_user: dict = Depends(get_current_user)
):
    """US 97 – יצירת קבוצה חדשה."""
    clean_name = group.name.strip()

    if not clean_name:
        raise HTTPException(
            status_code=422,
            detail="צריך להזין שם לקבוצה"
        )

    _reject_other_identity(
        group.owner_id,
        current_user,
        "לא ניתן ליצור קבוצה בשם משתמשת אחרת"
    )

    group_data = {
        "name": clean_name,
        "description": group.description.strip(),
        "icon": group.icon,
        "color": group.color,
        # הבעלות נקבעת לפי הטוקן ולא לפי גוף הבקשה
        "owner_id": str(current_user["id"]),
    }

    try:
        supabase = database.get_client()
        result = supabase.table("groups").insert(group_data).execute()

        if not result.data:
            raise HTTPException(
                status_code=500,
                detail="הקבוצה לא נשמרה"
            )

        return result.data[0]

    except HTTPException:
        raise

    except Exception as error:
        print(f"Failed to create group: {error}")
        raise HTTPException(
            status_code=500,
            detail="יצירת הקבוצה נכשלה"
        ) from error


@router.get("/users/{user_id}/groups")
def get_user_groups(
    user_id: str,
    current_user: dict = Depends(get_current_user)
):
    """US 100 – צפייה ברשימת הקבוצות של המשתמשת המחוברת."""

    _reject_other_identity(
        user_id,
        current_user,
        "אין הרשאה לצפות בקבוצות של משתמשת אחרת"
    )

    try:
        supabase = database.get_client()
        result = (
            supabase
            .table("groups")
            .select("*")
            .eq("owner_id", str(current_user["id"]))
            .execute()
        )
        return result.data or []
    except Exception as error:
        print(f"Failed to load groups: {error}")
        raise HTTPException(
            status_code=500,
            detail="טעינת הקבוצות נכשלה"
        ) from error


@router.get("/groups/{group_id}")
def get_group_details(
    group_id: str,
    current_user: dict = Depends(get_current_user)
):
    """US 102 – צפייה בפרטי קבוצה."""
    try:
        supabase = database.get_client()
        result = (
            supabase
            .table("groups")
            .select("*")
            .eq("id", group_id)
            .limit(1)
            .execute()
        )

        if not result.data:
            raise HTTPException(
                status_code=404,
                detail="הקבוצה לא נמצאה"
            )

        return result.data[0]

    except HTTPException:
        raise

    except Exception as error:
        print(f"Failed to load group details: {error}")
        raise HTTPException(
            status_code=500,
            detail="טעינת פרטי הקבוצה נכשלה"
        ) from error


@router.post("/groups/{group_id}/invite", status_code=status.HTTP_201_CREATED)
def invite_to_group(
    group_id: str,
    invite: GroupInvite,
    current_user: dict = Depends(get_current_user)
):
    """US 105 – הזמנת חברה רשומה לקבוצה (רק למנהלת)."""
    invite_email = str(invite.email).strip().lower()

    _reject_other_identity(
        invite.requester_id,
        current_user,
        "לא ניתן להזמין בשם משתמשת אחרת"
    )

    try:
        supabase = database.get_client()

        group_result = (
            supabase
            .table("groups")
            .select("id, owner_id")
            .eq("id", group_id)
            .limit(1)
            .execute()
        )
        if not group_result.data:
            raise HTTPException(status_code=404, detail="הקבוצה לא נמצאה")

        group = group_result.data[0]

        # המזמינה היא זו שבטוקן, ולכן ההרשאה נבדקת מולו
        if str(group["owner_id"]) != str(current_user["id"]):
            raise HTTPException(
                status_code=403,
                detail="רק מנהלת הקבוצה יכולה להזמין חברות"
            )

        user_result = (
            supabase
            .table("users")
            .select("id, email")
            .eq("email", invite_email)
            .limit(1)
            .execute()
        )
        if not user_result.data:
            raise HTTPException(
                status_code=404,
                detail="לא נמצאה משתמשת רשומה עם המייל הזה"
            )

        invited_user = user_result.data[0]

        existing_member = (
            supabase
            .table("group_members")
            .select("id")
            .eq("group_id", group_id)
            .eq("user_id", invited_user["id"])
            .limit(1)
            .execute()
        )
        if existing_member.data:
            raise HTTPException(
                status_code=409,
                detail="המשתמשת כבר חברה בקבוצה"
            )

        supabase.table("group_members").insert({
            "group_id": group_id,
            "user_id": invited_user["id"]
        }).execute()

        return {
            "message": "המשתמשת הוזמנה לקבוצה בהצלחה",
            "user": invited_user
        }

    except HTTPException:
        raise

    except Exception as error:
        print(f"Failed to invite user to group: {error}")
        raise HTTPException(
            status_code=500,
            detail="הזמנת המשתמשת נכשלה"
        ) from error
