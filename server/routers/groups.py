"""נתיבי הקבוצות: יצירה, רשימה, פרטים והזמנת חברים."""

from fastapi import APIRouter, HTTPException, status

import database
from models import GroupCreate, GroupInvite

router = APIRouter(prefix="/api", tags=["groups"])


def format_group(row: dict) -> dict:
    """התאמת שמות העמודות של Supabase למבנה שצד הלקוח מצפה לו."""
    return {
        **row,
        "owner_id": str(row.get("created_by")),
    }


@router.post("/groups", status_code=status.HTTP_201_CREATED)
def create_group(group: GroupCreate):
    """US 97 – יצירת קבוצה חדשה."""
    clean_name = group.name.strip()

    if not clean_name:
        raise HTTPException(
            status_code=422,
            detail="צריך להזין שם לקבוצה"
        )

    group_data = {
        "name": clean_name,
        "description": group.description.strip(),
        "icon": group.icon,
        "color": group.color,
        "created_by": int(group.owner_id),
    }

    try:
        supabase = database.get_client()
        result = supabase.table("groups").insert(group_data).execute()

        if not result.data:
            raise HTTPException(
                status_code=500,
                detail="הקבוצה לא נשמרה"
            )

        new_group = result.data[0]

        # הוספת היוצרת כמנהלת (admin) בטבלת group_members
        supabase.table("group_members").insert({
            "group_id": new_group["id"],
            "user_id": int(group.owner_id),
            "role": "admin",
        }).execute()

        return format_group(new_group)

    except HTTPException:
        raise

    except Exception as error:
        print(f"Failed to create group: {error}")
        raise HTTPException(
            status_code=500,
            detail="יצירת הקבוצה נכשלה"
        ) from error


@router.get("/users/{user_id}/groups")
def get_user_groups(user_id: str):
    """US 100 – צפייה ברשימת הקבוצות של המשתמשת."""
    try:
        supabase = database.get_client()
        result = (
            supabase
            .table("groups")
            .select("*")
            .eq("created_by", int(user_id))
            .execute()
        )
        return [format_group(row) for row in (result.data or [])]
    except Exception as error:
        print(f"Failed to load groups: {error}")
        raise HTTPException(
            status_code=500,
            detail="טעינת הקבוצות נכשלה"
        ) from error


@router.get("/groups/{group_id}")
def get_group_details(group_id: str):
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

        return format_group(result.data[0])

    except HTTPException:
        raise

    except Exception as error:
        print(f"Failed to load group details: {error}")
        raise HTTPException(
            status_code=500,
            detail="טעינת פרטי הקבוצה נכשלה"
        ) from error


@router.post("/groups/{group_id}/invite", status_code=status.HTTP_201_CREATED)
def invite_to_group(group_id: str, invite: GroupInvite):
    """US 105 – הזמנת חברה רשומה לקבוצה (רק למנהלת)."""
    invite_email = str(invite.email).strip().lower()

    try:
        supabase = database.get_client()

        group_result = (
            supabase
            .table("groups")
            .select("id, created_by")
            .eq("id", group_id)
            .limit(1)
            .execute()
        )
        if not group_result.data:
            raise HTTPException(status_code=404, detail="הקבוצה לא נמצאה")

        group = group_result.data[0]

        if str(group["created_by"]) != str(invite.requester_id):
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
            .select("group_id")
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
            "user_id": invited_user["id"],
            "role": "member",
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