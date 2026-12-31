"""נתיבי הקבוצות: יצירה, רשימה, פרטים, עדכון פרטים והזמנת חברים.

US 191 – כל נתיב כאן דורש טוקן תקף, וזהות המשתמשת נקבעת לפי הטוקן בלבד.
המזהים שנשלחים בגוף הבקשה או בכתובת נבדקים מול הטוקן, ואם הם אינם
תואמים הבקשה נדחית. כך לא ניתן לפעול בשם משתמשת אחרת.
"""

from typing import Optional
from uuid import UUID

from models import GroupCreate, GroupInvite, GroupMembersAdd, GroupUpdate

from fastapi import APIRouter, Depends, HTTPException, status

import database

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

def _count_group_members(supabase, group: dict) -> int:
    """סופר את חברות הקבוצה כולל היוצרת (ללא כפילויות)."""
    members_result = (
        supabase
        .table("group_members")
        .select("user_id")
        .eq("group_id", str(group["id"]))
        .execute()
    )
    member_ids = {str(group["owner_id"])}
    for row in members_result.data or []:
        member_ids.add(str(row["user_id"]))
    return len(member_ids)


def _count_group_events(supabase, group_id: str) -> int:
    """סופר את האירועים שמשויכים לקבוצה."""
    try:
        events_result = (
            supabase
            .table("events")
            .select("id")
            .eq("group_id", str(group_id))
            .execute()
        )
        return len(events_result.data or [])
    except Exception:
        # זמנית: אם עמודת group_id עדיין לא קיימת בטבלת events
        return 0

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
        current_user_id = str(current_user["id"])

        # 1. קבוצות שהמשתמשת יצרה
        owned_result = (
            supabase
            .table("groups")
            .select("*")
            .eq("owner_id", current_user_id)
            .execute()
        )
        groups_by_id = {
            str(group["id"]): group
            for group in (owned_result.data or [])
        }

        # 2. קבוצות שהמשתמשת צורפה אליהן ב-group_members
        memberships_result = (
            supabase
            .table("group_members")
            .select("group_id")
            .eq("user_id", current_user_id)
            .execute()
        )
        member_group_ids = [
            str(row["group_id"])
            for row in (memberships_result.data or [])
            if str(row["group_id"]) not in groups_by_id
        ]

        if member_group_ids:
            joined_result = (
                supabase
                .table("groups")
                .select("*")
                .in_("id", member_group_ids)
                .execute()
            )
            for group in (joined_result.data or []):
                groups_by_id[str(group["id"])] = group

        groups = list(groups_by_id.values())

        # 3. הוספת מספר חברות ומספר אירועים לכל קבוצה
        for group in groups:
            group["members_count"] = _count_group_members(supabase, group)
            group["events_count"] = _count_group_events(supabase, group["id"])

        return groups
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

        group = result.data[0]
        # חסימת גישה למי שאינה היוצרת ואינה חברה בקבוצה
        current_user_id = str(current_user["id"])
        if str(group["owner_id"]) != current_user_id:
            membership = (
                supabase
                .table("group_members")
                .select("id")
                .eq("group_id", group_id)
                .eq("user_id", current_user_id)
                .limit(1)
                .execute()
            )
            if not membership.data:
                raise HTTPException(
                    status_code=404,
                    detail="הקבוצה לא נמצאה"
                )
# US 102 (TASK 254) – שליפת חברות הקבוצה עם סימון יוצרת ומנהלת
        members_result = (
            supabase
            .table("group_members")
            .select("user_id, role")
            .eq("group_id", group_id)
            .execute()
        )
        owner_id = str(group["owner_id"])
        roles_by_user = {owner_id: "admin"}
        for row in members_result.data or []:
            uid = str(row["user_id"])
            if uid != owner_id:
                roles_by_user[uid] = row.get("role") or "member"

        member_ids = list(roles_by_user.keys())
        users_result = (
            supabase
            .table("users")
            .select("id, full_name")
            .in_("id", member_ids)
            .execute()
        )
        users_by_id = {
            str(u["id"]): u.get("full_name")
            for u in (users_result.data or [])
        }

        group["owner_name"] = users_by_id.get(owner_id)
        group["members"] = [
            {
                "id": uid,
                "name": users_by_id.get(uid) or "משתמשת",
                "is_owner": uid == owner_id,
                "is_admin": (uid == owner_id) or (role == "admin"),
            }
            for uid, role in roles_by_user.items()
        ]
        group["members_count"] = len(group["members"])

        # US 102 (TASK 254) – שליפת אירועים המשויכים לקבוצה עם שם מארגנת
        try:
            events_result = (
                supabase
                .table("events")
                .select("id, title, organizer_id, created_by")
                .eq("group_id", group_id)
                .execute()
            )
            events_data = events_result.data or []
            organizer_ids = list({
                str(ev.get("organizer_id") or ev.get("created_by"))
                for ev in events_data
                if ev.get("organizer_id") or ev.get("created_by")
            })
            organizers_by_id = {}
            if organizer_ids:
                org_result = (
                    supabase
                    .table("users")
                    .select("id, full_name")
                    .in_("id", organizer_ids)
                    .execute()
                )
                organizers_by_id = {
                    str(u["id"]): u.get("full_name")
                    for u in (org_result.data or [])
                }

            group["events"] = [
                {
                    "id": ev["id"],
                    "title": ev.get("title") or "אירוע",
                    "organizer_name": organizers_by_id.get(
                        str(ev.get("organizer_id") or ev.get("created_by"))
                    ),
                }
                for ev in events_data
            ]
            group["events_count"] = len(group["events"])
        except Exception:
            group["events"] = []
            group["events_count"] = 0

        return group
    
    except HTTPException:
        raise

    except Exception as error:
        print(f"Failed to load group details: {error}")
        raise HTTPException(
            status_code=500,
            detail="טעינת פרטי הקבוצה נכשלה"
        ) from error


def _is_group_admin(supabase, group: dict, user_id: str) -> bool:
    """US 98 – מנהלת היא מי שיצרה את הקבוצה, או חברה בתפקיד admin."""

    if str(group.get("owner_id")) == str(user_id):
        return True

    membership = (
        supabase
        .table("group_members")
        .select("role")
        .eq("group_id", str(group["id"]))
        .eq("user_id", user_id)
        .limit(1)
        .execute()
    )

    return bool(membership.data) and membership.data[0].get("role") == "admin"


@router.patch("/groups/{group_id}")
def update_group(
    group_id: UUID,
    changes: GroupUpdate,
    current_user: dict = Depends(get_current_user)
):
    """US 98 – עדכון שם, תיאור, סמל וצבע של קבוצה (רק למנהלת)."""

    updates = changes.model_dump(exclude_none=True)

    if "name" in updates:
        updates["name"] = updates["name"].strip()

        if not updates["name"]:
            raise HTTPException(
                status_code=422,
                detail="צריך להזין שם לקבוצה"
            )

    if "description" in updates:
        updates["description"] = updates["description"].strip()

    try:
        supabase = database.get_client()

        group_result = (
            supabase
            .table("groups")
            .select("id, owner_id")
            .eq("id", str(group_id))
            .limit(1)
            .execute()
        )

        if not group_result.data:
            raise HTTPException(status_code=404, detail="הקבוצה לא נמצאה")

        # קריטריונים 7 ו-8: ההרשאה נבדקת מול המשתמשת שבטוקן
        if not _is_group_admin(
            supabase,
            group_result.data[0],
            str(current_user["id"])
        ):
            raise HTTPException(
                status_code=403,
                detail="רק מנהלת הקבוצה יכולה לערוך את פרטי הקבוצה"
            )

        result = (
            supabase
            .table("groups")
            .update(updates)
            .eq("id", str(group_id))
            .execute()
        )

        if not result.data:
            raise HTTPException(status_code=404, detail="הקבוצה לא נמצאה")

        return result.data[0]

    except HTTPException:
        raise

    except Exception as error:
        print(f"Failed to update group: {error}")
        raise HTTPException(
            status_code=500,
            detail="עדכון פרטי הקבוצה נכשל"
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

@router.delete("/groups/{group_id}/leave")
def leave_group(
    group_id: str,
    current_user: dict = Depends(get_current_user)
):
    """US 104 – עזיבת קבוצה (חברה רגילה, לא היוצרת)."""
    current_user_id = str(current_user["id"])

    try:
        supabase = database.get_client()

        # 1. בדיקה שהקבוצה קיימת
        group_result = (
            supabase
            .table("groups")
            .select("id, owner_id")
            .eq("id", group_id)
            .limit(1)
            .execute()
        )
        if not group_result.data:
            raise HTTPException(
                status_code=404,
                detail="הקבוצה לא נמצאה"
            )

        group = group_result.data[0]

        # 2. בדיקה שהמשתמשת אינה היוצרת (owner_id)
        if str(group["owner_id"]) == current_user_id:
            raise HTTPException(
                status_code=400,
                detail="יוצרת הקבוצה לא יכולה לעזוב את הקבוצה"
            )

        # 3. מחיקת השורה מטבלת group_members (ורק אם היא באמת הייתה חברה)
        delete_result = (
            supabase
            .table("group_members")
            .delete()
            .eq("group_id", group_id)
            .eq("user_id", current_user_id)
            .execute()
        )
        if not delete_result.data:
            raise HTTPException(
                status_code=404,
                detail="משתמש זה לא חבר בקבוצה"
            )

        # 4. תשובת הצלחה
        return {"message": "עזבת את הקבוצה בהצלחה"}

    except HTTPException:
        raise

    except Exception as error:
        print(f"Failed to leave group: {error}")
        raise HTTPException(
            status_code=500,
            detail="עזיבת הקבוצה נכשלה"
        ) from error

@router.post("/groups/{group_id}/members", status_code=status.HTTP_201_CREATED)
def add_group_members(
    group_id: str,
    payload: GroupMembersAdd,
    current_user: dict = Depends(get_current_user)
):
    """US 105 (TASK 256) – צירוף כמה חברים מרשימת החברים שלי לקבוצה (רק למנהלת)."""
    current_user_id = str(current_user["id"])
    requested_ids = list(
        dict.fromkeys(str(uid).strip() for uid in payload.user_ids if str(uid).strip())
    )

    if not requested_ids:
        raise HTTPException(
            status_code=422,
            detail="יש לבחור לפחות חברה אחת לצירוף"
        )

    try:
        supabase = database.get_client()

        # 1. בדיקה שהקבוצה קיימת ושהמשתמשת מנהלת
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
        if not _is_group_admin(supabase, group, current_user_id):
            raise HTTPException(
                status_code=403,
                detail="רק מנהלת הקבוצה יכולה לצרף חברות"
            )

# 2. בדיקה שהמשתמשות המבוקשות קיימות בטבלת users
        users_result = (
            supabase
            .table("users")
            .select("id")
            .in_("id", requested_ids)
            .execute()
        )
        found_ids = {str(u["id"]) for u in (users_result.data or [])}
        missing_ids = [uid for uid in requested_ids if uid not in found_ids]
        if missing_ids:
            raise HTTPException(
                status_code=404,
                detail="חלק מהמשתמשות שנבחרו לא נמצאו במערכת"
            )

        # 4. סינון מי שכבר חברה בקבוצה (כדי למנוע כפילויות)
        existing_result = (
            supabase
            .table("group_members")
            .select("user_id")
            .eq("group_id", group_id)
            .execute()
        )
        existing_ids = {str(group["owner_id"])}
        for row in (existing_result.data or []):
            existing_ids.add(str(row["user_id"]))

        new_ids = [uid for uid in requested_ids if uid not in existing_ids]

        if new_ids:
            rows = [
                {"group_id": group_id, "user_id": uid}
                for uid in new_ids
            ]
            supabase.table("group_members").insert(rows).execute()

        return {
            "message": f"צורפו {len(new_ids)} חברות לקבוצה" if new_ids else "כל החברות שנבחרו כבר נמצאות בקבוצה",
            "added_ids": new_ids,
            "skipped_ids": [uid for uid in requested_ids if uid in existing_ids]
        }

    except HTTPException:
        raise

    except Exception as error:
        print(f"Failed to add group members: {error}")
        raise HTTPException(
            status_code=500,
            detail="צירוף החברות לקבוצה נכשל"
        ) from error