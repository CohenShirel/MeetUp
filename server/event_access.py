"""בקרת גישה לאירוע: פונקציות משותפות לכל ה-endpoints שעובדים על אירוע.

כל endpoint של אירוע (פרטים, הזמנות, ובהמשך צ'אט, ציוד, תשלומים וסקרים)
צריך לשאול את אותן שאלות: האם האירוע קיים? האם המשתמשת היא המארגנת?
האם האירוע עדיין פעיל? כדי שהתשובה תהיה זהה בכל מקום, הבדיקות כאן.
"""

import uuid

from fastapi import HTTPException, status

import event_repository
from errors import DatabaseError


def database_error() -> HTTPException:
    """ממיר שגיאת בסיס נתונים לתשובת 500 בלי לחשוף פרטים."""

    return HTTPException(
        status_code=500,
        detail="Database operation failed"
    )


def event_not_found() -> HTTPException:
    """404 אחיד: לא קיים, או שאין לה גישה לדעת שהוא קיים (US 126)."""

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
