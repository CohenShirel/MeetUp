"""US 168 – התראות: הרשימה שלי וסימון כולן כנקראו.
US 169 – סימון התראה אחת כנקראה בלחיצה עליה.

שני הנתיבים פועלים רק על ההתראות של המשתמשת המחוברת, לפי הטוקן.
"""

from fastapi import APIRouter, Depends, HTTPException

import event_reminders
import notification_repository
from errors import DatabaseError
from models import NotificationList, NotificationsRead
from security import get_current_user


router = APIRouter(prefix="/api/notifications", tags=["notifications"])


@router.get("", response_model=NotificationList)
def list_notifications(current_user: dict = Depends(get_current_user)):
    """מחזיר את ההתראות שלי, מהחדשה לישנה, ואת מספר אלה שלא נקראו."""

    try:
        notifications = notification_repository.list_for_user(
            current_user["id"]
        )

        # קריטריון 4: תזכורות לאירועים קרובים נוצרות בזמן טעינת ההתראות
        if event_reminders.create_missing(current_user["id"], notifications):
            notifications = notification_repository.list_for_user(
                current_user["id"]
            )

    except DatabaseError as error:
        raise HTTPException(
            status_code=500,
            detail="טעינת ההתראות נכשלה"
        ) from error

    return {
        "unread_count": sum(
            1 for notification in notifications if not notification["is_read"]
        ),
        "notifications": notifications
    }


@router.post("/read-all", response_model=NotificationsRead)
def read_all_notifications(current_user: dict = Depends(get_current_user)):
    """מסמן את כל ההתראות שלי כנקראו."""

    try:
        notification_repository.mark_all_read(current_user["id"])

    except DatabaseError as error:
        raise HTTPException(
            status_code=500,
            detail="עדכון ההתראות נכשל"
        ) from error

    return {"unread_count": 0}


@router.post("/{notification_id}/read", response_model=NotificationsRead)
def read_notification(
    notification_id: str,
    current_user: dict = Depends(get_current_user)
):
    """US 169 – מסמן התראה אחת כנקראה, ומחזיר את מונה הלא-נקראות המעודכן.

    הסימון מתבצע רק על התראה של המשתמשת המחוברת. מזהה שאינו קיים,
    או התראה של משתמשת אחרת, מחזירים 404 ואינם מגלים אם ההתראה קיימת.
    """

    try:
        updated = notification_repository.mark_read(
            notification_id, current_user["id"]
        )

        if not updated:
            raise HTTPException(
                status_code=404,
                detail="ההתראה לא נמצאה"
            )

        unread = notification_repository.unread_count(current_user["id"])

    except DatabaseError as error:
        raise HTTPException(
            status_code=500,
            detail="עדכון ההתראה נכשל"
        ) from error

    return {"unread_count": unread}
