"""בקרת גישה לאירוע: פונקציות משותפות לכל ה-endpoints שעובדים על אירוע.

כל endpoint של אירוע (פרטים, הזמנות, ובהמשך צ'אט, ציוד, תשלומים וסקרים)
צריך לשאול את אותן שאלות: האם האירוע קיים? האם המשתמשת היא המארגנת?
האם האירוע עדיין פעיל? כדי שהתשובה תהיה זהה בכל מקום, הבדיקות כאן.

איך משתמשים בנתיב חדש של אירוע (US 126, לכל הצוות):

    from event_access import get_accessible_event

    @router.get("/api/events/{event_id}/chat")
    def get_chat(event: dict = Depends(get_accessible_event)):
        ...  # כאן בטוח: המשתמשת היא המארגנת או מוזמנת שאישרה

    לפעולת ניהול (רק המארגנת): require_organizer(event_id, current_user).
"""

import uuid

from fastapi import Depends, HTTPException, status

import event_repository
import invitation_repository
from errors import DatabaseError
from security import get_current_user


def database_error() -> HTTPException:
    """ממיר שגיאת בסיס נתונים לתשובת 500 בלי לחשוף פרטים."""

    return HTTPException(
        status_code=500,
        detail="Database operation failed"
    )


def event_not_found() -> HTTPException:
    """404 אחיד: לא קיים, או שאין לה גישה לדעת שהוא קיים (US 126)."""

    # שימו לב: הלקוח (EventDetails, MyInvitations) מזהה 404 לפי הטקסט הזה
    return HTTPException(
        status_code=status.HTTP_404_NOT_FOUND,
        detail="האירוע לא נמצא"
    )


def is_organizer(event: dict, user: dict) -> bool:
    """האם המשתמשת המחוברת היא המארגנת של האירוע."""

    return str(event["organizer_id"]) == str(user["id"])


def find_event_or_404(event_id: str) -> dict:
    """מאתר אירוע, או מחזיר 404 אם המזהה אינו תקין או שהאירוע לא קיים."""

    try:
        uuid.UUID(str(event_id))

    except ValueError as error:
        raise event_not_found() from error

    try:
        event = event_repository.find_by_id(event_id)

    except DatabaseError as error:
        raise database_error() from error

    if event is None:
        raise event_not_found()

    return event


def require_active(event: dict) -> None:
    """חוסם שינוי של אירוע שבוטל (US 115 קריטריון 8, US 116 קריטריון 7)."""

    if event.get("status") == "cancelled":
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="לא ניתן לשנות אירוע שבוטל"
        )


def require_organizer(event_id: str, user: dict) -> dict:
    """מחזיר את האירוע רק אם המשתמשת המחוברת היא המארגנת שלו.

    US 113 קריטריון קבלה 6: רק המארגנת מקבלת הרשאות עריכה, ביטול ומחיקה.
    כל endpoint של ניהול אירוע עובר דרך הפונקציה הזו (403 למי שאינה המארגנת).
    """

    event = find_event_or_404(event_id)

    if not is_organizer(event, user):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="רק מארגנת האירוע יכולה לבצע פעולה זו"
        )

    return event


def has_accepted_invitation(event: dict, user: dict) -> bool:
    """US 126 קריטריון 2: האם המשתמשת אישרה את ההזמנה שלה לאירוע."""

    try:
        invitation = invitation_repository.find(event["id"], user["id"])

    except DatabaseError as error:
        raise database_error() from error

    return invitation is not None and invitation.get("status") == "accepted"


def require_event_access(event_id: str, user: dict) -> dict:
    """US 126 – מחזיר את האירוע רק למי שמותר לה לצפות בו, אחרת 404.

    מותר: המארגנת (קריטריון 1), ומוזמנת שאישרה (קריטריון 2), כל אחת בנפרד
    (קריטריון 4). אסור: מוזמנת שטרם אישרה (3), חברה בקבוצה בלי הזמנה (5),
    וכל משתמשת אחרת (6). מחזירים 404 ולא 403, כדי לא לחשוף שהאירוע קיים.
    הבדיקה נעשית מול ה-DB בכל בקשה, ולכן הסרת מוזמנת שוללת גישה מיד (10).
    קריטריון 11 (כללי US 116): אירוע מבוטל גלוי רק למארגנת.
    הרשאת צפייה לא נותנת ניהול (9): לניהול יש require_organizer.
    """

    event = find_event_or_404(event_id)

    if is_organizer(event, user):
        return event

    if event.get("status") == "cancelled":
        raise event_not_found()

    if not has_accepted_invitation(event, user):
        raise event_not_found()

    return event


def get_accessible_event(
    event_id: str,
    current_user: dict = Depends(get_current_user)
) -> dict:
    """US 126 – אותה בדיקה כ-Depends, לנתיבים עם {event_id} בכתובת.

    בלי טוקן: 401 (מ-get_current_user). בלי גישה: 404.
    """

    return require_event_access(event_id, current_user)
