"""US 132 – מסך האירועים שלי, ו-US 135 – סדר האירועים לפי תאריך."""

from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException

import event_queries
from errors import DatabaseError
from models import MyEvent
from security import get_current_user


router = APIRouter(prefix="/api/me", tags=["my-events"])

# אירוע שאין לו מועד סופי ממוין אחרי כל מי שכן נקבע לו מועד
NO_DATE = datetime.max.replace(tzinfo=timezone.utc)


def _by_final_date(card: dict) -> tuple:
    """US 135 – מפתח מיון: מועד סופי מהקרוב לרחוק, וללא מועד בסוף.

    אירוע בשלב סקר שטרם נסגר מגיע ללא מועד סופי, ולכן הוא נכלל
    בקבוצה האחרונה בהתאם לקריטריון 4.
    """

    moment = event_queries.parse_moment(card.get("scheduled_at"))

    if moment is None:
        return (1, NO_DATE)

    return (0, moment)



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

    # קריטריונים 1, 2 ו-3: סדר לפי המועד הסופי, ומי שאין לו מועד בסוף.
    # המיון יציב, ולכן אירועים ללא מועד נשארים מהחדש לישן
    cards.sort(key=_by_final_date)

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
