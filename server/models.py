"""מבני המידע שעוברים בין הלקוח לשרת."""
from typing import List
from typing import Annotated, Literal, Optional
from datetime import datetime, timezone
from urllib.parse import urlsplit

from pydantic import (
    AfterValidator,
    AwareDatetime,
    BaseModel,
    BeforeValidator,
    EmailStr,
    Field,
    StringConstraints,
    model_validator
)


# לשון הפנייה שנבחרה עבור המשתמשת
Salutation = Literal["female", "male"]


# שם משתמש: אותיות לטיניות, ספרות, נקודה, קו תחתון ומקף
USERNAME_PATTERN = r"^[A-Za-z0-9._-]{3,30}$"


class RegistrationRequest(BaseModel):
    """US 89 – הנתונים הנדרשים ליצירת חשבון חדש."""

    full_name: str = Field(min_length=2, max_length=80)
    username: str = Field(pattern=USERNAME_PATTERN)
    email: EmailStr
    password: str = Field(min_length=8, max_length=72)
    salutation: Salutation


class LoginRequest(BaseModel):
    """US 88 – הנתונים הנדרשים לכניסה עם חשבון קיים."""

    username: str = Field(min_length=3, max_length=30)
    password: str = Field(min_length=8, max_length=72)


class UserSummary(BaseModel):
    """פרטי המשתמשת המוחזרים לאחר הרשמה או כניסה מוצלחת."""

    id: str
    full_name: str
    username: str
    email: EmailStr
    salutation: Salutation


class AuthResponse(BaseModel):
    """תשובת השרת להרשמה או לכניסה, כולל טוקן הגישה למסך הראשי."""

    message: str
    access_token: str
    token_type: str = "bearer"
    expires_in: int
    user: UserSummary


class SalutationUpdate(BaseModel):
    """US 91 – לשון הפנייה שהמשתמשת בוחרת לעצמה."""

    salutation: Salutation


class Profile(BaseModel):
    """US 90 – הפרופיל האישי של המשתמשת המחוברת."""

    id: str
    full_name: str
    username: str
    email: EmailStr
    salutation: Salutation
    salutation_label: str
    salutation_badge: str
    created_at: Optional[str] = None


class SearchResult(BaseModel):
    """US 92 – פרטי המשתמשת שנמצאה בחיפוש."""

    id: str
    full_name: str
    email: EmailStr


class SearchResponse(BaseModel):
    """US 92 – תשובת החיפוש, גם כאשר לא נמצאה משתמשת מתאימה."""

    query: EmailStr
    found: bool
    message: str
    result: Optional[SearchResult] = None


class GroupCreate(BaseModel):
    """US 97 – הנתונים הנדרשים ליצירת קבוצה חדשה."""

    name: str = Field(min_length=1, max_length=80)
    description: str = Field(default="", max_length=500)
    icon: str = Field(min_length=1, max_length=16)
    color: str = Field(pattern=r"^#[0-9A-Fa-f]{6}$")
    owner_id: Optional[str] = None


class GroupUpdate(BaseModel):
    """US 98 – עדכון פרטי קבוצה. נשלחים רק השדות שמשתנים."""

    name: Optional[str] = Field(default=None, min_length=1, max_length=80)
    description: Optional[str] = Field(default=None, max_length=500)
    icon: Optional[str] = Field(default=None, min_length=1, max_length=16)
    color: Optional[str] = Field(default=None, pattern=r"^#[0-9A-Fa-f]{6}$")

    @model_validator(mode="after")
    def at_least_one_field(self):
        if all(
            value is None
            for value in (self.name, self.description, self.icon, self.color)
        ):
            raise ValueError("צריך לשלוח לפחות פרט אחד לעדכון")

        return self


class GroupInvite(BaseModel):
    """US 105 – הנתונים הנדרשים להזמנת חברה לקבוצה."""

    requester_id: Optional[str] = None
    email: EmailStr


class MyEvent(BaseModel):
    """US 132 ו-US 136 – כרטיס אירוע ברשימת האירועים שלי."""

    id: str
    name: str
    description: str = ""
    status: str = "active"
    is_organizer: bool = False
    created_at: Optional[str] = None

    # US 136 – פרטי הכרטיס
    organizer_name: Optional[str] = None
    invitee_count: int = 0
    group_names: list[str] = []
    scheduled_at: Optional[str] = None
    location: Optional[str] = None
    poll_status: Optional[str] = None
    cost: Optional[str] = None

# ---------------------------------------------------------------------------
# אירועים (US 113, 114, 115, 118, 119, 178, 181)
# ---------------------------------------------------------------------------

# שם ותיאור: רווחים בקצוות נמחקים, ולכן טקסט של רווחים בלבד נחשב ריק
EventName = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=100)
]
EventDescription = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=2000)
]
EventLocation = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=200)
]


def _blank_to_none(value):
    """שדה רשות שנשלח ריק נחשב כאילו אין בו ערך."""

    if isinstance(value, str) and not value.strip():
        return None

    return value


def _waze_only(value: str) -> str:
    """US 120 – המשתתפות לוחצות על הקישור, ולכן מותרת רק כתובת https של Waze."""

    parts = urlsplit(value)
    host = (parts.hostname or "").lower()

    # הדפדפן קורא \ כמו /, ולכן https://evil.com\.waze.com היה נפתח ב-evil.com
    suspicious = "@" in parts.netloc or any(
        char == "\\" or char.isspace() or not char.isprintable()
        for char in value
    )

    if suspicious or parts.scheme != "https" or not (
        host == "waze.com" or host.endswith(".waze.com")
    ):
        raise ValueError("קישור Waze צריך להתחיל ב-https://waze.com")

    return value


# US 120 – קישור Waze שהמארגנת מזינה בעצמה
WazeUrl = Annotated[
    Optional[Annotated[
        str,
        StringConstraints(strip_whitespace=True, max_length=500),
        AfterValidator(_waze_only)
    ]],
    BeforeValidator(_blank_to_none)
]

# מצב האירוע: פעיל, או מבוטל (US 116)
EventStatus = Literal["active", "cancelled"]
DateMode = Literal["fixed", "poll"]


def _parse_iso_datetime(value: str) -> datetime:
    """מפרש מחרוזת ISO (כולל סיומת Z) ל-datetime עם אזור זמן."""
    normalized = value.strip()
    if normalized.endswith(("Z", "z")):
        normalized = normalized[:-1] + "+00:00"
    parsed = datetime.fromisoformat(normalized)
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    return parsed


def _validate_future_deadline(value: str) -> None:
    """מוודא שדד-ליין להצבעה הוא תאריך תקין ועתידי."""
    try:
        parsed = _parse_iso_datetime(value)
    except ValueError as exc:
        raise ValueError("דד-ליין להצבעה אינו בפורמט תאריך תקין") from exc

    if parsed <= datetime.now(timezone.utc):
        raise ValueError("דד-ליין להצבעה חייב להיות בעתיד")


class EventCreateRequest(BaseModel):
    """US 113–114, 118–119, 178, 181 – יצירת אירוע."""

    name: EventName
    description: EventDescription
    group_ids: list[str] = Field(default_factory=list, max_length=20)

    # US 119
    location: Optional[EventLocation] = None
    location_tbd: bool = False
    # US 120
    waze_url: WazeUrl = None

    # US 178
    date_mode: DateMode = "fixed"
    fixed_datetime: Optional[str] = None

    # US 181
    poll_deadline: Optional[str] = None
    date_options: list[str] = Field(default_factory=list, max_length=20)

    @model_validator(mode="after")
    def validate_location_and_dates(self):
        if self.location_tbd:
            self.location = None

        if self.date_mode == "poll":
            cleaned_options = [
                opt.strip() for opt in self.date_options if opt and opt.strip()
            ]
            if len(cleaned_options) < 2:
                raise ValueError("בסקר תאריכים יש להזין לפחות 2 מועדים")
            self.date_options = cleaned_options
            if not self.poll_deadline or not self.poll_deadline.strip():
                raise ValueError("בסקר תאריכים חובה לבחור דד-ליין להצבעה")
            _validate_future_deadline(self.poll_deadline)

        return self


class EventUpdateRequest(BaseModel):
    """US 115, 118–119, 178, 181 – עדכון אירוע."""

    name: Optional[EventName] = None
    description: Optional[EventDescription] = None
    location: Optional[EventLocation] = None
    location_tbd: Optional[bool] = None
    date_mode: Optional[DateMode] = None
    fixed_datetime: Optional[str] = None
    poll_deadline: Optional[str] = None
    date_options: Optional[list[str]] = None
    waze_url: WazeUrl = None

    @model_validator(mode="after")
    def validate_update(self):
        if self.location_tbd is True:
            self.location = None

        if self.date_mode == "poll":
            cleaned_options = [
                opt.strip()
                for opt in (self.date_options or [])
                if opt and opt.strip()
            ]
            if len(cleaned_options) < 2:
                raise ValueError("בסקר תאריכים יש להזין לפחות 2 מועדים")
            self.date_options = cleaned_options
            if not self.poll_deadline or not self.poll_deadline.strip():
                raise ValueError("בסקר תאריכים חובה לבחור דד-ליין להצבעה")
        elif self.date_mode != "fixed" and self.date_options is not None:
            cleaned_options = [
                opt.strip() for opt in self.date_options if opt and opt.strip()
            ]
            if len(cleaned_options) < 2:
                raise ValueError("בסקר תאריכים יש להזין לפחות 2 מועדים")
            self.date_options = cleaned_options

        if (
            self.date_mode != "fixed"
            and self.poll_deadline is not None
            and self.poll_deadline.strip()
        ):
            _validate_future_deadline(self.poll_deadline)

        return self


class EventGroup(BaseModel):
    """US 114 – קבוצה שהאירוע משויך אליה."""

    id: str
    name: str

class PollOption(BaseModel):
    """US 179 – אפשרות מועד בסקר עם מזהה, כמות קולות והאם המשתמשת הצביעה לה."""

    id: str
    option_datetime: str
    vote_count: int = 0
    selected_by_me: bool = False

class EventDetails(BaseModel):
    """פרטי אירוע כפי שהם מוחזרים ללקוח."""

    id: str
    name: str
    description: str
    organizer_id: str
    status: EventStatus
    is_organizer: bool
    groups: list[EventGroup] = Field(default_factory=list)
    location: Optional[str] = None
    location_tbd: bool = False
    date_mode: DateMode = "fixed"
    fixed_datetime: Optional[str] = None
    poll_deadline: Optional[str] = None
    date_options: list[str] = Field(default_factory=list)
    poll_closed_at: Optional[str] = None
    poll_options: list[PollOption] = Field(default_factory=list)
    created_at: Optional[str] = None
    updated_at: Optional[str] = None
    waze_url: Optional[str] = None

# ---------------------------------------------------------------------------
# קבוצות שאני חברה בהן (US 114, לבחירת קבוצות באירוע)
# ---------------------------------------------------------------------------

class GroupSummary(BaseModel):
    """קבוצה שהמשתמשת חברה בה, ותפקידה בה."""

    id: str
    name: str
    role: Literal["admin", "member"]


# ---------------------------------------------------------------------------
# הזמנות לאירוע (US 121, 125)
# ---------------------------------------------------------------------------

# מצב הזמנה: ממתינה לאישור, או אושרה (US 125)
InvitationStatus = Literal["pending", "accepted"]


class InvitationCreateRequest(BaseModel):
    """US 121 – הזמנת משתמשת רשומה לפי כתובת המייל שלה."""

    email: EmailStr


class Invitee(BaseModel):
    """US 121 – מוזמנת לאירוע, כפי שהמארגנת רואה אותה ברשימת המוזמנים."""

    user_id: str
    full_name: str
    email: str
    status: InvitationStatus
    invited_at: Optional[str] = None


class PendingInvitation(BaseModel):
    """US 125 – הזמנה שממתינה לאישור שלי.

    רק שם האירוע ושם המארגנת: פרטי האירוע נפתחים רק אחרי האישור (קריטריון 6).
    """

    event_id: str
    event_name: str
    organizer_name: str
    invited_at: Optional[str] = None


class InvitationAccepted(BaseModel):
    """US 125 – תשובה לאישור הזמנה."""

    event_id: str
    status: InvitationStatus


# ---------------------------------------------------------------------------
# התראות (US 168)
# ---------------------------------------------------------------------------

# סוגי ההתראות, זהים ל-check של הטבלה ב-schema.sql
NotificationType = Literal[
    "friend_request",
    "group_added",
    "event_invitation",
    "event_cancelled",
    "event_reminder"
]


class Notification(BaseModel):
    """US 168 – התראה אחת ברשימת ההתראות שלי."""

    id: str
    type: NotificationType
    message: str
    target_id: Optional[str] = None
    is_read: bool
    created_at: str


class NotificationList(BaseModel):
    """US 168 – ההתראות שלי, מהחדשה לישנה, ומספר אלה שלא נקראו."""

    unread_count: int
    notifications: list[Notification]


class NotificationsRead(BaseModel):
    """US 168 – תשובה לסימון כל ההתראות כנקראו."""

    unread_count: int

class PollVotesUpdateRequest(BaseModel):
    """US 179 – מזהי המועדים שהמשתתפת מסמנת בסקר (רשימה ריקה מסירה הצבעות)."""

    option_ids: list[str] = Field(default_factory=list, max_length=20)


class PollVotesResponse(BaseModel):
    """US 179 – מצב הסקר המעודכן לאחר שמירת הצבעה."""

    event_id: str
    poll_closed_at: Optional[str] = None
    poll_options: list[PollOption] = Field(default_factory=list)
    selected_option_ids: list[str] = Field(default_factory=list)


class DateOptionCreateRequest(BaseModel):
    """US 182 – מועד שהמארגנת מוסיפה לסקר פתוח. חייב לכלול אזור זמן."""

    option_datetime: AwareDatetime


class FinalDateRequest(BaseModel):
    """US 182 – האפשרות שנבחרה כמועד הסופי של האירוע."""

    option_id: str

class GroupMembersAdd(BaseModel):
    user_ids: List[str]