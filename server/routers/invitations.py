"""הזמנות לאירוע: US 121 (הזמנת משתמשות רשומות)."""

from fastapi import APIRouter, Depends, HTTPException, status

import invitation_repository
import user_repository
from errors import DatabaseError
from event_access import (
    database_error,
    is_organizer,
    require_active,
    require_organizer
)
from models import InvitationCreateRequest, Invitee
from security import get_current_user


router = APIRouter(prefix="/api", tags=["invitations"])


def _already_invited() -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_409_CONFLICT,
        detail="המשתמשת כבר הוזמנה לאירוע"
    )


def _to_invitee(invitation: dict, user: dict) -> Invitee:
    """בונה שורה ברשימת המוזמנים מההזמנה ומפרטי המשתמשת."""

    return Invitee(
        user_id=str(user["id"]),
        full_name=user["full_name"],
        email=user["email"],
        status=invitation["status"],
        invited_at=(
            str(invitation["created_at"])
            if invitation.get("created_at") else None
        )
    )


# ---------------------------------------------------------------------------
# US 121 – הזמנת משתמשת רשומה לאירוע
# ---------------------------------------------------------------------------

@router.post(
    "/events/{event_id}/invitations",
    response_model=Invitee,
    status_code=status.HTTP_201_CREATED
)
def invite_user(
    event_id: str,
    details: InvitationCreateRequest,
    current_user: dict = Depends(get_current_user)
):
    """המארגנת מזמינה משתמשת רשומה לאירוע לפי המייל שלה."""

    # קריטריון 4: רק המארגנת מזמינה. הזמנה לא נותנת הרשאות ניהול
    event = require_organizer(event_id, current_user)

    # אין הזמנות חדשות לאירוע שבוטל
    require_active(event)

    try:
        # קריטריון 1: רק משתמשים רשומים
        invited_user = user_repository.find_by_email(details.email)

        if invited_user is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="לא נמצאה משתמשת רשומה עם המייל הזה"
            )

        if is_organizer(event, invited_user):
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="את המארגנת של האירוע, אין צורך להזמין אותך"
            )

        # קריטריון 3: כל מוזמנת מופיעה ברשימה פעם אחת בלבד
        if invitation_repository.find(event["id"], invited_user["id"]):
            raise _already_invited()

        # קריטריון 2: אין בדיקה של חברות בקבוצות, אפשר להזמין כל משתמשת רשומה
        # קריטריון 5: ההזמנה נוצרת "ממתינה", וגישה נפתחת רק אחרי אישור (US 125)
        invitation = invitation_repository.create_invitation(
            event_id=event["id"],
            user_id=invited_user["id"],
            invited_by=current_user["id"]
        )

    except invitation_repository.DuplicateInvitationError as error:
        # בקשה מקבילה הספיקה ליצור את ההזמנה בין הבדיקה להוספה
        raise _already_invited() from error

    except DatabaseError as error:
        raise database_error() from error

    return _to_invitee(invitation, invited_user)


# ---------------------------------------------------------------------------
# US 121 – רשימת המוזמנים של האירוע
# ---------------------------------------------------------------------------

@router.get("/events/{event_id}/invitations", response_model=list[Invitee])
def list_invitees(
    event_id: str,
    current_user: dict = Depends(get_current_user)
):
    """קריטריון 3: המארגנת רואה את כל המוזמנות ואת מצב ההזמנה של כל אחת."""

    event = require_organizer(event_id, current_user)

    try:
        invitees = []

        for invitation in invitation_repository.list_by_event(event["id"]):
            user = user_repository.find_by_id(invitation["user_id"])

            # משתמשת שנמחקה בינתיים לא מוצגת (ההזמנה שלה נמחקת ב-cascade)
            if user is not None:
                invitees.append(_to_invitee(invitation, user))

    except DatabaseError as error:
        raise database_error() from error

    return invitees
