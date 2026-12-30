"""הזמנות לאירוע: US 121 (הזמנה), US 125 (אישור) ו-US 127 (הסרה)."""

from fastapi import APIRouter, Depends, HTTPException, Path, status

import event_repository
import invitation_repository
import notification_repository
import salutation
import user_repository
from errors import DatabaseError
from event_access import (
    database_error,
    event_not_found,
    find_event_or_404,
    is_organizer,
    require_active,
    require_organizer
)
from models import (
    InvitationAccepted,
    InvitationCreateRequest,
    Invitee,
    PendingInvitation
)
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
                detail=salutation.pick(
                    current_user.get("salutation"),
                    "את המארגנת של האירוע, אין צורך להזמין אותך",
                    "אתה המארגן של האירוע, אין צורך להזמין אותך"
                )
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

    # US 168: התראה למוזמנת. רק שם האירוע ושם המארגנת, כי שאר הפרטים
    # נפתחים אחרי האישור (US 125 קריטריון 6)
    notification_repository.notify(
        user_id=invited_user["id"],
        type="event_invitation",
        message=(
            f"הוזמנת לאירוע \"{event['name']}\" "
            f"על ידי {current_user['full_name']}"
        ),
        target_id=event["id"]
    )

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


# ---------------------------------------------------------------------------
# US 127 – הסרת מוזמנת מהאירוע
# ---------------------------------------------------------------------------

@router.delete(
    "/events/{event_id}/invitations/{user_id}",
    status_code=status.HTTP_204_NO_CONTENT
)
def remove_invitee(
    event_id: str,
    user_id: int = Path(gt=0, le=2**63 - 1),
    current_user: dict = Depends(get_current_user)
):
    """המארגנת מסירה מוזמנת מהאירוע, גם אם היא כבר אישרה."""

    # קריטריון 1: רק המארגנת. קריטריון 9: לא באירוע שבוטל
    event = require_organizer(event_id, current_user)
    require_active(event)

    try:
        invitation = invitation_repository.find(event["id"], str(user_id))

        if invitation is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="המשתמשת לא נמצאת ברשימת המוזמנות"
            )

        # קודם ההצבעות שלה בסקר (US 179) ורק אז ההזמנה: אם משהו נכשל באמצע,
        # היא עדיין ברשימה ואפשר להסיר שוב. בסדר ההפוך ההצבעות היו נתקעות
        event_repository.replace_user_votes(
            event["id"], str(user_id), []
        )

        # קריטריונים 3, 5–7: הגישה והרשימות נבדקות מול ההזמנה בכל בקשה,
        # ולכן מחיקת ההזמנה שוללת אותן מיד
        invitation_repository.delete(invitation["id"])

    except DatabaseError as error:
        raise database_error() from error


# ---------------------------------------------------------------------------
# US 125 – ההזמנות שממתינות לאישור שלי
# ---------------------------------------------------------------------------

@router.get("/invitations/mine", response_model=list[PendingInvitation])
def list_my_pending_invitations(current_user: dict = Depends(get_current_user)):
    """מחזיר את ההזמנות שלי שעוד לא אישרתי, לאירועים שלא בוטלו."""

    try:
        invitations = invitation_repository.list_pending_for_user(
            current_user["id"]
        )
        events = {
            str(event["id"]): event
            for event in event_repository.list_by_ids(
                [invitation["event_id"] for invitation in invitations]
            )
        }

        pending = []

        for invitation in invitations:
            event = events.get(str(invitation["event_id"]))

            # US 116: אירוע שבוטל כבר לא נגיש למוזמנות
            if event is None or event.get("status") == "cancelled":
                continue

            organizer = user_repository.find_by_id(event["organizer_id"])

            pending.append(PendingInvitation(
                event_id=str(event["id"]),
                event_name=event["name"],
                organizer_name=organizer["full_name"] if organizer else "",
                invited_at=(
                    str(invitation["created_at"])
                    if invitation.get("created_at") else None
                )
            ))

    except DatabaseError as error:
        raise database_error() from error

    return pending


# ---------------------------------------------------------------------------
# US 125 – אישור הזמנה לאירוע
# ---------------------------------------------------------------------------

@router.post("/events/{event_id}/accept", response_model=InvitationAccepted)
def accept_invitation(
    event_id: str,
    current_user: dict = Depends(get_current_user)
):
    """המוזמנת מאשרת את ההזמנה שלה, ומיד מקבלת גישה לאירוע.

    קריטריון 8: בלי התחברות מקבלים 401 (get_current_user), כך שמי שלא
    רשומה נדרשת להירשם או להתחבר קודם.
    """

    event = find_event_or_404(event_id)

    try:
        # קריטריונים 1 ו-2: כל מוזמנת מאשרת רק את ההזמנה שלה, לפי הטוקן
        invitation = invitation_repository.find(event["id"], current_user["id"])

    except DatabaseError as error:
        raise database_error() from error

    # מי שלא הוזמנה, או אירוע שבוטל (US 116): 404, בלי לחשוף שהאירוע קיים
    if invitation is None or event.get("status") == "cancelled":
        raise event_not_found()

    if invitation["status"] != "accepted":
        try:
            # קריטריון 3: המצב מתעדכן ל"אושרה"
            invitation_repository.accept(invitation["id"])

        except DatabaseError as error:
            raise database_error() from error

    # קריטריונים 4 ו-5: מעכשיו require_event_access מאשר גישה, בלי לחכות לאף אחת.
    # קריטריון 7: ההזמנה לא משנה את organizer_id, ולכן אין הרשאות ניהול.
    return InvitationAccepted(event_id=str(event["id"]), status="accepted")
