"""סיפורי משתמש 113–117: יצירה, צפייה, עריכה, ביטול ומחיקה של אירועים."""

from fastapi import APIRouter, Depends, HTTPException, status

import event_repository
import group_repository
import invitation_repository
from errors import DatabaseError
from event_access import (
    database_error,
    event_not_found,
    is_organizer,
    require_active,
    require_event_access,
    require_organizer
)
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
        is_organizer=is_organizer(event, user),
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
        raise database_error() from error

    return _to_details(event, current_user, groups)


# ---------------------------------------------------------------------------
# US 113 – האירועים שאני מארגנת
# US 126 – והאירועים שאישרתי את ההזמנה אליהם
# ---------------------------------------------------------------------------

@router.get("/mine", response_model=list[EventDetails])
def list_my_events(current_user: dict = Depends(get_current_user)):
    """מחזיר את האירועים שהמשתמשת מארגנת או אישרה, מהחדש לישן.

    US 126 קריטריון 7: אירוע שאין לה גישה אליו לא מופיע ברשימה.
    קריטריון 11 (US 116 קריטריון 6): אירוע מבוטל לא מופיע למוזמנות.
    """

    try:
        organized = event_repository.list_by_organizer(current_user["id"])
        accepted = event_repository.list_by_ids(
            invitation_repository.list_accepted_event_ids(current_user["id"])
        )

    except DatabaseError as error:
        raise database_error() from error

    events = {str(event["id"]): event for event in organized}

    for event in accepted:
        if event.get("status") != "cancelled":
            events.setdefault(str(event["id"]), event)

    ordered = sorted(
        events.values(),
        key=lambda event: str(event.get("created_at") or ""),
        reverse=True
    )

    return [_to_details(event, current_user) for event in ordered]


# ---------------------------------------------------------------------------
# US 113 – צפייה באירוע
# ---------------------------------------------------------------------------

@router.get("/{event_id}", response_model=EventDetails)
def get_event(
    event_id: str,
    current_user: dict = Depends(get_current_user)
):
    """מחזיר את פרטי האירוע למארגנת ולמוזמנות שאישרו (US 126).

    כל משתמשת אחרת מקבלת 404, כדי לא לחשוף שהאירוע קיים.
    US 114 קריטריון קבלה 6: חברות בקבוצה לא נותנת גישה לאירוע.
    """

    event = require_event_access(event_id, current_user)

    try:
        groups = _event_groups(event["id"])

    except DatabaseError as error:
        raise database_error() from error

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
        raise database_error() from error

    if updated is None:
        raise event_not_found()

    # קריטריון 5: מחזירים את הפרטים המעודכנים
    return _to_details(updated, current_user, groups)
