"""סיפורי משתמש 113–117: יצירה, צפייה, עריכה, ביטול ומחיקה של אירועים."""

import uuid

from fastapi import APIRouter, Depends, HTTPException, status

import event_repository
from errors import DatabaseError
from models import EventCreateRequest, EventDetails
from security import get_current_user


router = APIRouter(prefix="/api/events", tags=["events"])


# ---------------------------------------------------------------------------
# פונקציות עזר משותפות
# ---------------------------------------------------------------------------

def _database_error() -> HTTPException:
    """ממיר שגיאת בסיס נתונים לתשובת 500 בלי לחשוף פרטים."""

    return HTTPException(
        status_code=500,
        detail="Database operation failed"
    )


def _is_organizer(event: dict, user: dict) -> bool:
    """האם המשתמשת המחוברת היא המארגנת של האירוע."""

    return str(event["organizer_id"]) == str(user["id"])


def _to_details(event: dict, user: dict) -> EventDetails:
    """בונה את פרטי האירוע המוחזרים ללקוח."""

    return EventDetails(
        id=str(event["id"]),
        name=event["name"],
        description=event["description"],
        organizer_id=str(event["organizer_id"]),
        status=event.get("status", "active"),
        is_organizer=_is_organizer(event, user),
        created_at=(
            str(event["created_at"]) if event.get("created_at") else None
        ),
        updated_at=(
            str(event["updated_at"]) if event.get("updated_at") else None
        )
    )


def _find_event_or_404(event_id: str) -> dict:
    """מאתר אירוע, או מחזיר 404 אם המזהה אינו תקין או שהאירוע לא קיים."""

    not_found = HTTPException(
        status_code=status.HTTP_404_NOT_FOUND,
        detail="האירוע לא נמצא"
    )

    try:
        uuid.UUID(str(event_id))

    except ValueError as error:
        raise not_found from error

    try:
        event = event_repository.find_by_id(event_id)

    except DatabaseError as error:
        raise _database_error() from error

    if event is None:
        raise not_found

    return event


def require_organizer(event_id: str, user: dict) -> dict:
    """מחזיר את האירוע רק אם המשתמשת המחוברת היא המארגנת שלו.

    US 113 קריטריון קבלה 6: רק המארגנת מקבלת הרשאות עריכה, ביטול ומחיקה.
    כל endpoint של ניהול אירוע (US 115, 116, 117) עובר דרך הפונקציה הזו.
    """

    event = _find_event_or_404(event_id)

    if not _is_organizer(event, user):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="רק מארגנת האירוע יכולה לבצע פעולה זו"
        )

    return event


# ---------------------------------------------------------------------------
# US 113 – יצירת אירוע עצמאי
# ---------------------------------------------------------------------------

@router.post(
    "",
    response_model=EventDetails,
    status_code=status.HTTP_201_CREATED
)
def create_event(
    details: EventCreateRequest,
    current_user: dict = Depends(get_current_user)
):
    """יוצר אירוע חדש שאינו משויך לקבוצה."""

    # קריטריון קבלה 3: שם ותיאור חובה (נאכף ב-EventCreateRequest)
    # קריטריון קבלה 2 ו-4: האירוע נשמר כאירוע עצמאי, ללא קבוצה
    # קריטריון קבלה 5: המשתמשת המחוברת היא המארגנת, לפי הטוקן בלבד
    try:
        event = event_repository.create_event(
            name=details.name,
            description=details.description,
            organizer_id=current_user["id"]
        )

    except DatabaseError as error:
        raise _database_error() from error

    return _to_details(event, current_user)


# ---------------------------------------------------------------------------
# US 113 – האירועים שאני מארגנת
# ---------------------------------------------------------------------------

@router.get("/mine", response_model=list[EventDetails])
def list_my_events(current_user: dict = Depends(get_current_user)):
    """מחזיר את האירועים שהמשתמשת המחוברת מארגנת."""

    try:
        events = event_repository.list_by_organizer(current_user["id"])

    except DatabaseError as error:
        raise _database_error() from error

    return [_to_details(event, current_user) for event in events]


# ---------------------------------------------------------------------------
# US 113 – צפייה באירוע
# ---------------------------------------------------------------------------

@router.get("/{event_id}", response_model=EventDetails)
def get_event(
    event_id: str,
    current_user: dict = Depends(get_current_user)
):
    """מחזיר את פרטי האירוע למארגנת שלו.

    עד שיהיו הזמנות (US 126), רק המארגנת רשאית לצפות. כל משתמשת אחרת
    מקבלת 404, כדי לא לחשוף שהאירוע קיים.
    """

    event = _find_event_or_404(event_id)

    if not _is_organizer(event, current_user):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="האירוע לא נמצא"
        )

    return _to_details(event, current_user)
