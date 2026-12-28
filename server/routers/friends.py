"""US 93 ו-US 94 – בקשות חברות: שליחה, ניהול בקשות נכנסות ורשימת החברים."""

from datetime import datetime, timezone
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field

import database
import notification_repository
import user_repository
from errors import DatabaseError
from security import get_current_user


router = APIRouter(prefix="/api/friends", tags=["friends"])


class FriendRequest(BaseModel):
    """מזהה המשתמשת שאליה נשלחת הבקשה."""

    # users.id הוא bigint ב-Supabase
    receiver_id: int = Field(gt=0, le=2**63 - 1)


@router.post("/requests", status_code=status.HTTP_201_CREATED)
def send_friend_request(
    request: FriendRequest,
    current_user: dict = Depends(get_current_user),
):
    """שומר בקשת חברות חדשה בין שתי משתמשות."""

    sender_id = int(current_user["id"])
    receiver_id = request.receiver_id

    if sender_id == receiver_id:
        raise HTTPException(status_code=400, detail="לא ניתן לשלוח בקשה לעצמך")

    try:
        if user_repository.find_by_id(receiver_id) is None:
            raise HTTPException(status_code=404, detail="המשתמשת לא נמצאה")

        client = database.get_client()
        for sender, receiver in (
            (sender_id, receiver_id),
            (receiver_id, sender_id),
        ):
            existing = (
                client.table("friendships")
                .select("id, status")
                .eq("sender_id", sender)
                .eq("receiver_id", receiver)
                .limit(1)
                .execute()
            )
            if existing.data:
                raise HTTPException(
                    status_code=409,
                    detail="כבר קיים קשר או בקשת חברות בין המשתמשות",
                )

        result = (
            client.table("friendships")
            .insert({
                "sender_id": sender_id,
                "receiver_id": receiver_id,
                "status": "pending",
            })
            .execute()
        )
        if not result.data:
            raise HTTPException(status_code=500, detail="שמירת הבקשה נכשלה")

        friend_request = result.data[0]

        # US 168: התראה למקבלת הבקשה
        notification_repository.notify(
            user_id=receiver_id,
            type="friend_request",
            message=f"בקשת חברות חדשה מאת {current_user['full_name']}",
            target_id=friend_request["id"],
        )

        return friend_request

    except HTTPException:
        raise
    except DatabaseError as error:
        raise HTTPException(status_code=500, detail="שמירת הבקשה נכשלה") from error
    except Exception as error:
        # 23505 = הפרת ייחודיות: בקשה מקבילה נשמרה בין הבדיקה לשמירה
        if getattr(error, "code", None) == "23505":
            raise HTTPException(
                status_code=409,
                detail="כבר קיים קשר או בקשת חברות בין המשתמשות",
            ) from error
        print(f"Failed to create friend request: {error}")
        raise HTTPException(status_code=500, detail="שמירת הבקשה נכשלה") from error


# US 93 / Task 227 – תוויות הסטטוס שהלקוח מציג
STATUS_LABELS = {
    "pending": "ממתינה לאישור",
    "accepted": "אושרה",
    "rejected": "נדחתה",
}


@router.get("/requests/sent")
def list_sent_friend_requests(current_user: dict = Depends(get_current_user)):
    """מחזיר את בקשות החברות שהמשתמשת המחוברת שלחה, מהחדשה לישנה."""

    sender_id = int(current_user["id"])

    try:
        rows = (
            database.get_client()
            .table("friendships")
            .select("id, receiver_id, status, created_at")
            .eq("sender_id", sender_id)
            .execute()
        ).data or []

        requests = []
        for row in sorted(
            rows, key=lambda item: str(item.get("created_at") or ""), reverse=True
        ):
            receiver = user_repository.find_by_id(row["receiver_id"])
            if receiver is None:
                continue

            requests.append({
                "id": str(row["id"]),
                "receiver_id": str(row["receiver_id"]),
                "receiver_full_name": receiver["full_name"],
                "receiver_email": receiver["email"],
                "status": row["status"],
                "status_label": STATUS_LABELS.get(row["status"], row["status"]),
                "created_at": row.get("created_at"),
            })

        return requests

    except DatabaseError as error:
        raise HTTPException(status_code=500, detail="טעינת הבקשות נכשלה") from error
    except Exception as error:
        print(f"Failed to load sent friend requests: {error}")
        raise HTTPException(status_code=500, detail="טעינת הבקשות נכשלה") from error


# ---------------------------------------------------------------------------
# US 94 / Task 228 – ניהול בקשות חברות נכנסות
# ---------------------------------------------------------------------------

def _user_details(user: dict) -> dict:
    """פרטי המשתמשת שמוצגים ברשימות החברים והבקשות."""

    return {
        "id": str(user["id"]),
        "full_name": user["full_name"],
        "username": user.get("username", ""),
        "email": user["email"],
    }


def _by_newest(rows: list, column: str) -> list:
    """מיון שורות מהחדשה לישנה לפי עמודת תאריך."""

    return sorted(rows, key=lambda row: str(row.get(column) or ""), reverse=True)


@router.get("/requests/received")
def list_received_friend_requests(current_user: dict = Depends(get_current_user)):
    """קריטריונים 1 ו-2: בקשות ממתינות שהתקבלו, עם פרטי השולחת."""

    receiver_id = int(current_user["id"])

    try:
        rows = (
            database.get_client()
            .table("friendships")
            .select("id, sender_id, status, created_at")
            .eq("receiver_id", receiver_id)
            .eq("status", "pending")
            .execute()
        ).data or []

        requests = []
        for row in _by_newest(rows, "created_at"):
            sender = user_repository.find_by_id(row["sender_id"])
            if sender is None:
                continue

            requests.append({
                "id": str(row["id"]),
                "sender": _user_details(sender),
                "status": row["status"],
                "status_label": STATUS_LABELS["pending"],
                "created_at": row.get("created_at"),
            })

        return requests

    except DatabaseError as error:
        raise HTTPException(status_code=500, detail="טעינת הבקשות נכשלה") from error
    except Exception as error:
        print(f"Failed to load received friend requests: {error}")
        raise HTTPException(status_code=500, detail="טעינת הבקשות נכשלה") from error


def _respond_to_request(request_id: UUID, new_status: str, current_user: dict):
    """מאשר או דוחה בקשה ממתינה שנשלחה למשתמשת המחוברת בלבד."""

    receiver_id = int(current_user["id"])
    client = database.get_client()

    try:
        found = (
            client.table("friendships")
            .select("id, sender_id, receiver_id, status")
            .eq("id", str(request_id))
            .limit(1)
            .execute()
        ).data

        # בקשה של מישהי אחרת נראית כאילו אינה קיימת
        if not found or int(found[0]["receiver_id"]) != receiver_id:
            raise HTTPException(status_code=404, detail="הבקשה לא נמצאה")

        if found[0]["status"] != "pending":
            raise HTTPException(status_code=409, detail="הבקשה כבר טופלה")

        # העדכון מותנה בסטטוס ממתין, כך ששתי תגובות מקבילות לא ידרסו זו את זו
        updated = (
            client.table("friendships")
            .update({
                "status": new_status,
                "updated_at": datetime.now(timezone.utc).isoformat(),
            })
            .eq("id", str(request_id))
            .eq("receiver_id", receiver_id)
            .eq("status", "pending")
            .execute()
        ).data
        if not updated:
            raise HTTPException(status_code=409, detail="הבקשה כבר טופלה")

        row = updated[0]
        return {
            "id": str(row["id"]),
            "sender_id": str(row["sender_id"]),
            "status": row["status"],
            "status_label": STATUS_LABELS[row["status"]],
        }

    except HTTPException:
        raise
    except Exception as error:
        print(f"Failed to update friend request: {error}")
        raise HTTPException(status_code=500, detail="עדכון הבקשה נכשל") from error


@router.post("/requests/{request_id}/accept")
def accept_friend_request(
    request_id: UUID,
    current_user: dict = Depends(get_current_user),
):
    """קריטריונים 3 ו-5: אישור הבקשה, והשולחת נכנסת לרשימת החברים."""

    return _respond_to_request(request_id, "accepted", current_user)


@router.post("/requests/{request_id}/reject")
def reject_friend_request(
    request_id: UUID,
    current_user: dict = Depends(get_current_user),
):
    """קריטריונים 4 ו-6: דחיית הבקשה, והיא יוצאת מרשימת הממתינות."""

    return _respond_to_request(request_id, "rejected", current_user)


@router.get("")
def list_friends(current_user: dict = Depends(get_current_user)):
    """קריטריון 5: רשימת החברים, כלומר בקשות שאושרו בשני הכיוונים."""

    user_id = int(current_user["id"])

    try:
        client = database.get_client()
        friendships = []
        for my_column, friend_column in (
            ("sender_id", "receiver_id"),
            ("receiver_id", "sender_id"),
        ):
            rows = (
                client.table("friendships")
                .select(f"id, {friend_column}, updated_at")
                .eq(my_column, user_id)
                .eq("status", "accepted")
                .execute()
            ).data or []
            friendships += [
                {"id": row["id"], "friend_id": row[friend_column],
                 "updated_at": row.get("updated_at")}
                for row in rows
            ]

        friends = []
        for row in _by_newest(friendships, "updated_at"):
            friend = user_repository.find_by_id(row["friend_id"])
            if friend is None:
                continue

            friends.append({
                **_user_details(friend),
                "friendship_id": str(row["id"]),
                "friends_since": row.get("updated_at"),
            })

        return friends

    except DatabaseError as error:
        raise HTTPException(status_code=500, detail="טעינת החברים נכשלה") from error
    except Exception as error:
        print(f"Failed to load friends: {error}")
        raise HTTPException(status_code=500, detail="טעינת החברים נכשלה") from error
