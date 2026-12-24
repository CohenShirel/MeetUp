"""מבני המידע שעוברים בין הלקוח לשרת."""

from typing import Annotated, Literal, Optional

from pydantic import (
    BaseModel,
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
# אירועים
# ---------------------------------------------------------------------------

# שם ותיאור: רווחים בקצוות נמחקים, ולכן טקסט של רווחים בלבד נחשב ריק
EventName = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=100)
]
EventDescription = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=2000)
]

# מצב האירוע: פעיל, או מבוטל (US 116)
EventStatus = Literal["active", "cancelled"]


class EventCreateRequest(BaseModel):
    """US 113 – הנתונים הנדרשים ליצירת אירוע: שם ותיאור חובה.

    US 114 – אפשר לשייך את האירוע לקבוצה אחת או יותר שאני חברה בהן.
    רשימה ריקה פירושה אירוע עצמאי (US 113).
    """

    name: EventName
    description: EventDescription
    group_ids: list[str] = Field(default_factory=list, max_length=20)


class EventUpdateRequest(BaseModel):
    """US 115 – הפרטים הניתנים לעריכה. שדה שלא נשלח נשאר ללא שינוי."""

    name: Optional[EventName] = None
    description: Optional[EventDescription] = None


class EventGroup(BaseModel):
    """US 114 – קבוצה שהאירוע משויך אליה."""

    id: str
    name: str


class EventDetails(BaseModel):
    """US 113 – פרטי אירוע כפי שהם מוחזרים ללקוח."""

    id: str
    name: str
    description: str
    organizer_id: str
    status: EventStatus
    is_organizer: bool
    groups: list[EventGroup] = Field(default_factory=list)
    created_at: Optional[str] = None
    updated_at: Optional[str] = None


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
