"""US 132 – מסך האירועים שלי."""

from fastapi import APIRouter, Depends, HTTPException

import event_queries
from errors import DatabaseError
from models import MyEvent
from security import get_current_user


router = APIRouter(prefix="/api/me", tags=["my-events"])


@router.get("/events", response_model=list[MyEvent])
def list_my_events(current_user: dict = Depends(get_current_user)):
    """מחזיר את האירועים שהמשתמשת מארגנת או שאישרה את ההזמנה אליהם."""

    try:
        events = event_queries.my_events(str(current_user["id"]))

    except DatabaseError as error:
        raise HTTPException(
            status_code=500,
            detail="Database operation failed"
        ) from error

    try:
        cards = [event_queries.card_details(event) for event in events]

    except DatabaseError as error:
        raise HTTPException(
            status_code=500,
            detail="Database operation failed"
        ) from error

    return [
        MyEvent(
            id=str(card["id"]),
            name=card["name"],
            description=card.get("description") or "",
            status=card.get("status", "active"),
            is_organizer=bool(card.get("is_organizer")),
            created_at=(
                str(card["created_at"]) if card.get("created_at") else None
            ),
            organizer_name=card.get("organizer_name"),
            invitee_count=card.get("invitee_count", 0),
            group_names=card.get("group_names") or [],
            scheduled_at=card.get("scheduled_at"),
            location=card.get("location"),
            poll_status=card.get("poll_status"),
            cost=card.get("cost")
        )
        for card in cards
    ]
