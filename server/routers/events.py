"""סיפורי משתמש 113–117: יצירה, צפייה, עריכה, ביטול ומחיקה של אירועים."""

import uuid

from fastapi import APIRouter, Depends, HTTPException, status

import event_repository
import group_repository
from errors import DatabaseError
from models import (
    EventCreateRequest,
    EventDetails,
    EventGroup,
    EventUpdateRequest
)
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


def _to_details(
    event: dict,
    user: dict,
    groups: list[EventGroup] | None = None
) -> EventDetails:
    """בונה את פרטי האירוע המוחזרים ללקוח."""

    return EventDetails(
        id=str(event["id"]),
        name=event["name"],
        description=event["description"],
        organizer_id=str(event["organizer_id"]),
        status=event.get("status", "active"),
        is_organizer=_is_organizer(event, user),
        groups=groups or [],
        created_at=(
            str(event["created_at"]) if event.get("created_at") else None
        ),
        updated_at=(
            str(event["updated_at"]) if event.get("updated_at") else None
        )
    )


def _event_groups(event_id: str) -> list[EventGroup]:
    """US 114 – מחזיר את הקבוצות שהאירוע משויך אליהן."""

    group_ids = event_repository.list_group_ids(event_id)

    return [
        EventGroup(id=str(group["id"]), name=group["name"])
        for group in group_repository.find_by_ids(group_ids)
    ]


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


def require_active(event: dict) -> None:
    """חוסם שינוי של אירוע שבוטל (US 115 קריטריון 8, US 116 קריטריון 7)."""

    if event.get("status") == "cancelled":
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="לא ניתן לערוך אירוע שבוטל"
        )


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
# US 114 – יצירת אירוע שקשור לקבוצה אחת או יותר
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
    """יוצר אירוע חדש: עצמאי (US 113) או משויך לקבוצות (US 114)."""

    # US 114 קריטריון קבלה 2: אפשר לבחור כמה קבוצות. כפילויות נמחקות.
    group_ids = list(dict.fromkeys(str(gid) for gid in details.group_ids))

    try:
        # US 114 קריטריונים 1 ו-3: כל חברה בקבוצה רשאית, גם אם אינה מנהלת.
        # קבוצה שאינני חברה בה (או שלא קיימת) נדחית, והאירוע לא נוצר.
        # אירוע עצמאי (בלי קבוצות) לא צריך לפנות ל-DB של החברויות
        my_group_ids = {
            str(row["group_id"])
            for row in group_repository.list_memberships(current_user["id"])
        } if group_ids else set()

        if any(gid not in my_group_ids for gid in group_ids):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="אפשר לשייך אירוע רק לקבוצות שאת חברה בהן"
            )

        # US 113 קריטריון קבלה 3: שם ותיאור חובה (נאכף ב-EventCreateRequest)
        # US 113 קריטריונים 2 ו-4: בלי קבוצות, האירוע נשמר כאירוע עצמאי
        # US 113/114 קריטריון קבלה 5: המארגנת נלקחת מהטוקן בלבד
        event = event_repository.create_event(
            name=details.name,
            description=details.description,
            organizer_id=current_user["id"]
        )

        # US 114 קריטריון קבלה 4: השיוך לקבוצות נשמר.
        # אם השיוך נכשל, מוחקים את האירוע, כדי שלא יישאר אירוע "עצמאי" בטעות
        try:
            event_repository.link_groups(event["id"], group_ids)

        except DatabaseError:
            event_repository.delete_event(event["id"])
            raise

        groups = _event_groups(event["id"])

    except DatabaseError as error:
        raise _database_error() from error

    return _to_details(event, current_user, groups)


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

    # US 114 קריטריון קבלה 6: חברות בקבוצה לא נותנת גישה לאירוע
    if not _is_organizer(event, current_user):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="האירוע לא נמצא"
        )

    try:
        groups = _event_groups(event["id"])

    except DatabaseError as error:
        raise _database_error() from error

    return _to_details(event, current_user, groups)


# ---------------------------------------------------------------------------
# US 115 – עריכת פרטי אירוע
# ---------------------------------------------------------------------------

@router.patch("/{event_id}", response_model=EventDetails)
def update_event(
    event_id: str,
    changes: EventUpdateRequest,
    current_user: dict = Depends(get_current_user)
):
    """מעדכן את שם האירוע ו/או התיאור שלו."""

    # קריטריונים 1 ו-7: רק המארגנת, גם לא מנהלת של קבוצה משויכת
    event = require_organizer(event_id, current_user)

    # קריטריון 8: אין עריכה של אירוע שבוטל
    # קריטריון 6: אין חסימה לפי תאריך, אז אירוע פעיל שתאריכו עבר עדיין ניתן לעריכה
    require_active(event)

    # קריטריון 3: רק השדות הניתנים לעריכה (שם ותיאור)
    values = changes.model_dump(exclude_none=True)

    if not values:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="לא נשלחו פרטים לעדכון"
        )

    try:
        # קריטריון 4: השינויים נשמרים
        updated = event_repository.update_event(event["id"], values)
        groups = _event_groups(event["id"])

    except DatabaseError as error:
        raise _database_error() from error

    if updated is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="האירוע לא נמצא"
        )

    # קריטריון 5: מחזירים את הפרטים המעודכנים
    return _to_details(updated, current_user, groups)
