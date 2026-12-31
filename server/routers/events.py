"""סיפורי משתמש 113–119, 178, 179, 181, 182: יצירה, צפייה, עריכה, ביטול, מחיקה, מיקום, מועדים וסקר."""

from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, status

import event_repository
import group_repository
import invitation_repository
import notification_repository
import salutation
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
    DateOptionCreateRequest,
    EventCreateRequest,
    EventDetails,
    EventGroup,
    EventUpdateRequest,
    FinalDateRequest,
    PollOption,
    PollVotesResponse,
    PollVotesUpdateRequest
)
from security import get_current_user


router = APIRouter(prefix="/api/events", tags=["events"])

# US 182 – השדות שקובעים את מועד האירוע, ונעולים אחרי שנקבע מועד סופי
SCHEDULE_FIELDS = {
    "date_mode", "fixed_datetime", "poll_deadline", "date_options"
}

# כמו ב-EventCreateRequest וב-PollVotesUpdateRequest
MAX_DATE_OPTIONS = 20


# ---------------------------------------------------------------------------
# פונקציות עזר משותפות
# ---------------------------------------------------------------------------

def _is_deadline_passed(poll_deadline: str | None) -> bool:
    """בודק אם הדד-ליין של הסקר כבר עבר."""

    if not poll_deadline:
        return False
    try:
        parsed = event_repository.parse_iso_datetime(str(poll_deadline))
    except ValueError:
        return False
    return parsed <= datetime.now(timezone.utc)


def _poll_already_closed() -> HTTPException:
    """US 182 – 409 אחיד לכל שינוי של מועדים אחרי שהסקר נסגר."""

    return HTTPException(
        status_code=status.HTTP_409_CONFLICT,
        detail="כבר נקבע מועד סופי, ולא ניתן לשנות את המועדים"
    )


def _require_open_poll(event_id: str, user: dict) -> dict:
    """US 182 – מחזיר את האירוע רק למארגנת שלו, ורק אם יש בו סקר פתוח."""

    event = require_organizer(event_id, user)
    require_active(event)

    if event.get("date_mode") != "poll":
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="לאירוע זה אין סקר תאריכים"
        )

    if event.get("poll_closed_at"):
        raise _poll_already_closed()

    return event


def _build_poll_options(
    option_rows: list[dict],
    votes: list[dict],
    user_id: str,
) -> tuple[list[PollOption], list[str]]:
    """US 179, 180 – בונה את אפשרויות הסקר עם קולות, שמות המצביעות והבחירה שלי."""

    user_key = str(user_id)
    counts: dict[str, int] = {}
    my_option_ids: set[str] = set()
    voters_by_option: dict[str, list[str]] = {}

    voter_ids = [str(vote["user_id"]) for vote in votes if vote.get("user_id")]
    user_names = event_repository.list_user_names(voter_ids) if voter_ids else {}

    for vote in votes:
        option_id = str(vote["option_id"])
        voter_id = str(vote["user_id"])
        counts[option_id] = counts.get(option_id, 0) + 1
        if voter_id == user_key:
            my_option_ids.add(option_id)
        voter_name = user_names.get(voter_id)
        if voter_name:
            voters_by_option.setdefault(option_id, []).append(voter_name)

    poll_options = [
        PollOption(
            id=row["id"],
            option_datetime=row["option_datetime"],
            vote_count=counts.get(row["id"], 0),
            selected_by_me=row["id"] in my_option_ids,
            voter_names=voters_by_option.get(row["id"], []),
        )
        for row in option_rows
    ]
    selected_ids = [
        row["id"] for row in option_rows if row["id"] in my_option_ids
    ]
    return poll_options, selected_ids

def _to_details(
    event: dict,
    user: dict,
    groups: list[EventGroup] | None = None,
    date_options: list[str] | None = None,
    poll_options: list[PollOption] | None = None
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
        location=event.get("location"),
        location_tbd=bool(event.get("location_tbd", False)),
        date_mode=event.get("date_mode", "fixed"),
        fixed_datetime=(
            str(event["fixed_datetime"]) if event.get("fixed_datetime") else None
        ),
        poll_deadline=(
            str(event["poll_deadline"]) if event.get("poll_deadline") else None
        ),
        poll_closed_at=(
            str(event["poll_closed_at"]) if event.get("poll_closed_at") else None
        ),
        date_options=date_options or [],
        poll_options=poll_options or [],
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
# US 113–114, 118–119, 178, 181 – יצירת אירוע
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

    group_ids = list(dict.fromkeys(str(gid) for gid in details.group_ids))

    try:
        my_group_ids = (
            group_repository.roles_by_group(current_user["id"])
            if group_ids else {}
        )

        if any(gid not in my_group_ids for gid in group_ids):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=salutation.pick(
                    current_user.get("salutation"),
                    "אפשר לשייך אירוע רק לקבוצות שאת חברה בהן",
                    "אפשר לשייך אירוע רק לקבוצות שאתה חבר בהן"
                )
            )

        event = event_repository.create_event(
            name=details.name,
            description=details.description,
            organizer_id=current_user["id"],
            location=details.location,
            location_tbd=details.location_tbd,
            date_mode=details.date_mode,
            fixed_datetime=details.fixed_datetime,
            poll_deadline=details.poll_deadline
        )

        try:
            event_repository.link_groups(event["id"], group_ids)
            if details.date_mode == "poll":
                event_repository.replace_date_options(
                    event["id"], details.date_options
                )
        except DatabaseError:
            event_repository.delete_event(event["id"])
            raise

        groups = _event_groups(event["id"])
        date_options: list[str] = []
        poll_options: list[PollOption] = []
        if details.date_mode == "poll":
            option_rows = event_repository.list_date_option_rows(event["id"])
            date_options = [row["option_datetime"] for row in option_rows]
            poll_options, _ = _build_poll_options(
                option_rows, [], current_user["id"]
            )

    except DatabaseError as error:
        raise database_error() from error

    return _to_details(event, current_user, groups, date_options, poll_options)


# ---------------------------------------------------------------------------
# צפייה באירוע
# ---------------------------------------------------------------------------

@router.get("/{event_id}", response_model=EventDetails)
def get_event(
    event_id: str,
    current_user: dict = Depends(get_current_user)
):
    """מחזיר את פרטי האירוע למארגנת ולמוזמנות שאישרו (US 126)."""

    event = require_event_access(event_id, current_user)

    try:
        groups = _event_groups(event["id"])
        date_options: list[str] = []
        poll_options: list[PollOption] = []
        if event.get("date_mode") == "poll":
            option_rows = event_repository.list_date_option_rows(event["id"])
            votes = event_repository.list_votes(event["id"])
            date_options = [row["option_datetime"] for row in option_rows]
            poll_options, _ = _build_poll_options(
                option_rows, votes, current_user["id"]
            )
    except DatabaseError as error:
        raise database_error() from error

    return _to_details(event, current_user, groups, date_options, poll_options)


# ---------------------------------------------------------------------------
# עריכת פרטי אירוע
# ---------------------------------------------------------------------------

@router.patch("/{event_id}", response_model=EventDetails)
def update_event(
    event_id: str,
    changes: EventUpdateRequest,
    current_user: dict = Depends(get_current_user)
):
    """מעדכן את פרטי האירוע (שם, תיאור, מיקום, מועד/סקר)."""

    event = require_organizer(event_id, current_user)
    require_active(event)

    values = changes.model_dump(exclude_none=True)

    # US 182 קריטריון 3: המועדים נעולים גם כאן, ושאר הפרטים ניתנים לעריכה
    if event.get("poll_closed_at") and SCHEDULE_FIELDS & values.keys():
        raise _poll_already_closed()

    date_options = values.pop("date_options", None)

    if not values and date_options is None:
        raise HTTPException(
            status_code=422,
            detail="לא נשלחו פרטים לעדכון"
        )

    try:
        updated = event
        if values:
            updated = event_repository.update_event(event["id"], values)
            if updated is None:
                raise event_not_found()

        if date_options is not None:
            event_repository.replace_date_options(event["id"], date_options)

        groups = _event_groups(event["id"])
        option_rows = event_repository.list_date_option_rows(event["id"])
        options = [row["option_datetime"] for row in option_rows]
        poll_options: list[PollOption] = []
        if updated.get("date_mode") == "poll":
            votes = event_repository.list_votes(event["id"])
            poll_options, _ = _build_poll_options(
                option_rows, votes, current_user["id"]
            )
    except DatabaseError as error:
        raise database_error() from error

    return _to_details(updated, current_user, groups, options, poll_options)


# ---------------------------------------------------------------------------
# US 116 – ביטול אירוע
# ---------------------------------------------------------------------------

@router.post("/{event_id}/cancel", response_model=EventDetails)
def cancel_event(
    event_id: str,
    current_user: dict = Depends(get_current_user)
):
    """מבטל אירוע פעיל ומודיע לכל המוזמנות. הביטול סופי."""

    # קריטריון 1: רק המארגנת
    event = require_organizer(event_id, current_user)

    try:
        # המוזמנות נשלפות לפני הביטול: אם השליפה נכשלת האירוע נשאר פעיל
        # ואפשר לנסות שוב, במקום אירוע מבוטל שאף אחת לא יודעת עליו
        invitations = invitation_repository.list_by_event(event["id"])

        # קריטריון 2: המצב משתנה ל"מבוטל". מכאן event_access ורשימת
        # האירועים מסתירים אותו מהמוזמנות (4, 6) וחוסמים עריכה (7)
        cancelled = event_repository.cancel_event(event["id"])

    except DatabaseError as error:
        raise database_error() from error

    # קריטריון 8: הביטול סופי, ולכן אירוע שכבר בוטל לא מבוטל שוב
    if cancelled is None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="האירוע כבר בוטל"
        )

    # קריטריון 5: כל המוזמנות, גם מי שעוד לא אישרה (US 168)
    for invitation in invitations:
        notification_repository.notify(
            user_id=invitation["user_id"],
            type="event_cancelled",
            message=(
                f"האירוע \"{event['name']}\" "
                f"בוטל על ידי {current_user['full_name']}"
            ),
            target_id=event["id"]
        )

    # קריטריון 3: המארגנת ממשיכה לראות את האירוע, עכשיו כמבוטל
    return get_event(event["id"], current_user)


# ---------------------------------------------------------------------------
# US 117 – מחיקת אירוע
# ---------------------------------------------------------------------------

@router.delete("/{event_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_event(
    event_id: str,
    current_user: dict = Depends(get_current_user)
):
    """מוחק את האירוע לצמיתות, עם כל מה ששייך אליו."""

    # קריטריון 1: רק המארגנת.
    # קריטריונים 2 ו-3: מותר גם אחרי שנשלחו הזמנות וגם אחרי ביטול, ולכן
    # אין כאן require_active. חסימה בגלל תשלומים ששולמו שייכת ל-US 154
    event = require_organizer(event_id, current_user)

    try:
        # קריטריון 4: ההזמנות, השיוך לקבוצות, המועדים וההצבעות נמחקים איתו
        # ב-DB (on delete cascade), וכל פנייה אליו מחזירה מעכשיו 404
        event_repository.delete_event(event["id"])

    except DatabaseError as error:
        raise database_error() from error


# ---------------------------------------------------------------------------
# US 179 – שמירת הצבעה בסקר תאריכים
# ---------------------------------------------------------------------------

@router.put("/{event_id}/votes", response_model=PollVotesResponse)
def save_poll_votes(
    event_id: str,
    payload: PollVotesUpdateRequest,
    current_user: dict = Depends(get_current_user)
):
    """שומר את בחירות המשתמשת בסקר התאריכים (רשימה ריקה מסירה הצבעות)."""

    event = require_event_access(event_id, current_user)
    require_active(event)

    if event.get("date_mode") != "poll":
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="לאירוע זה אין סקר תאריכים פעיל"
        )

    if event.get("poll_closed_at"):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="הסקר נסגר, לא ניתן לשנות הצבעה"
        )

    if _is_deadline_passed(event.get("poll_deadline")):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="המועד האחרון להצבעה עבר"
        )

    requested_ids = list(
        dict.fromkeys(
            str(option_id).strip()
            for option_id in payload.option_ids
            if str(option_id).strip()
        )
    )

    try:
        option_rows = event_repository.list_date_option_rows(event["id"])
        valid_ids = {row["id"] for row in option_rows}
        if any(option_id not in valid_ids for option_id in requested_ids):
            raise HTTPException(
                status_code=422,
                detail="אחד המועדים שנבחרו אינו שייך לסקר של אירוע זה"
            )

        event_repository.replace_user_votes(
            event["id"], current_user["id"], requested_ids
        )
        votes = event_repository.list_votes(event["id"])
    except DatabaseError as error:
        raise database_error() from error

    poll_options, selected_ids = _build_poll_options(
        option_rows, votes, current_user["id"]
    )

    return PollVotesResponse(
        event_id=str(event["id"]),
        poll_closed_at=(
            str(event["poll_closed_at"]) if event.get("poll_closed_at") else None
        ),
        poll_options=poll_options,
        selected_option_ids=selected_ids
    )


# ---------------------------------------------------------------------------
# US 182 – הוספת מועד לסקר וקביעת המועד הסופי
# ---------------------------------------------------------------------------

@router.post(
    "/{event_id}/date-options",
    response_model=EventDetails,
    status_code=status.HTTP_201_CREATED
)
def add_date_option(
    event_id: str,
    details: DateOptionCreateRequest,
    current_user: dict = Depends(get_current_user)
):
    """המארגנת מוסיפה מועד לסקר פתוח. ההצבעות שכבר נשמרו לא משתנות."""

    event = _require_open_poll(event_id, current_user)

    if details.option_datetime <= datetime.now(timezone.utc):
        raise HTTPException(
            status_code=422,
            detail="המועד חייב להיות בעתיד"
        )

    try:
        existing = event_repository.list_date_options(event["id"])

        if len(existing) >= MAX_DATE_OPTIONS:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"אפשר להציע עד {MAX_DATE_OPTIONS} מועדים בסקר"
            )

        # משווים רגעים ולא טקסט, כי אותו מועד יכול להגיע באזור זמן אחר
        if any(
            event_repository.parse_iso_datetime(option)
            == details.option_datetime
            for option in existing
        ):
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="המועד הזה כבר קיים בסקר"
            )

        event_repository.add_date_option(event["id"], details.option_datetime)

    except DatabaseError as error:
        raise database_error() from error

    return get_event(event["id"], current_user)


@router.post("/{event_id}/final-date", response_model=EventDetails)
def set_final_date(
    event_id: str,
    details: FinalDateRequest,
    current_user: dict = Depends(get_current_user)
):
    """המארגנת בוחרת את המועד הסופי מתוך אפשרויות הסקר, והסקר נסגר."""

    # קריטריון 3: רק המארגנת, ורק פעם אחת
    event = _require_open_poll(event_id, current_user)

    try:
        chosen = next(
            (
                row for row in event_repository.list_date_option_rows(event["id"])
                if row["id"] == details.option_id
            ),
            None
        )

        if chosen is None:
            raise HTTPException(
                status_code=422,
                detail="המועד שנבחר אינו שייך לסקר של אירוע זה"
            )

        # אי אפשר לשנות את הבחירה, ולכן מועד שעבר נדחה ולא ננעל בטעות
        if event_repository.parse_iso_datetime(
            chosen["option_datetime"]
        ) <= datetime.now(timezone.utc):
            raise HTTPException(
                status_code=422,
                detail="המועד שנבחר כבר עבר"
            )

        # קריטריון 2: תאריך האירוע מתעדכן, והסקר מסומן כסגור. מכאן ההצבעה
        # (save_poll_votes) ועריכת המועדים (update_event) מחזירות 409
        closed = event_repository.close_poll(
            event["id"], chosen["option_datetime"]
        )

    except DatabaseError as error:
        raise database_error() from error

    if closed is None:
        raise _poll_already_closed()

    return get_event(event["id"], current_user)
