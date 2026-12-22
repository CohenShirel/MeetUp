"""US 93 – שליחת בקשת חברות."""

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field

import database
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
        return result.data[0]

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
