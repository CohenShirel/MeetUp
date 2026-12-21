"""מבני המידע שעוברים בין הלקוח לשרת."""

from typing import Literal, Optional

from pydantic import BaseModel, EmailStr, Field


# לשון הפנייה שנבחרה עבור המשתמשת
Salutation = Literal["female", "male"]


class RegistrationRequest(BaseModel):
    """US 89 – הנתונים הנדרשים ליצירת חשבון חדש."""

    full_name: str = Field(min_length=2, max_length=80)
    email: EmailStr
    salutation: Salutation


class LoginRequest(BaseModel):
    """US 88 – הנתונים הנדרשים לכניסה עם חשבון קיים."""

    full_name: str = Field(min_length=2, max_length=80)
    email: EmailStr


class UserSummary(BaseModel):
    """פרטי המשתמשת המוחזרים לאחר הרשמה או כניסה מוצלחת."""

    id: str
    full_name: str
    email: EmailStr
    salutation: Salutation


class AuthResponse(BaseModel):
    """תשובת השרת להרשמה או לכניסה, כולל טוקן הגישה למסך הראשי."""

    message: str
    access_token: str
    token_type: str = "bearer"
    expires_in: int
    user: UserSummary


class Profile(BaseModel):
    """US 90 – הפרופיל האישי של המשתמשת המחוברת."""

    id: str
    full_name: str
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


class GroupInvite(BaseModel):
    """US 105 – הנתונים הנדרשים להזמנת חברה לקבוצה."""

    requester_id: Optional[str] = None
    email: EmailStr
