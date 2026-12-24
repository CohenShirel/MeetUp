"""סיפורי משתמש 89 ו-88: יצירת חשבון חדש וכניסה לחשבון קיים."""

from fastapi import APIRouter, HTTPException, status

import config
import salutation as salutation_text
import security
import user_repository
from errors import DatabaseError
from models import AuthResponse, LoginRequest, RegistrationRequest, UserSummary


router = APIRouter(prefix="/api", tags=["authentication"])


def _build_summary(user: dict) -> UserSummary:
    """בונה את פרטי המשתמשת המוחזרים ללקוח, ללא הסיסמה."""

    return UserSummary(
        id=str(user["id"]),
        full_name=user["full_name"],
        username=user["username"],
        email=user["email"],
        salutation=user.get("salutation", "female")
    )


def _build_auth_response(user: dict, message: str) -> AuthResponse:
    """בונה תשובת כניסה הכוללת טוקן גישה למסך הראשי."""

    summary = _build_summary(user)

    access_token = security.create_access_token(
        user_id=summary.id,
        email=summary.email
    )

    return AuthResponse(
        message=message,
        access_token=access_token,
        expires_in=config.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
        user=summary
    )


# ---------------------------------------------------------------------------
# US 89 – יצירת חשבון משתמש חדש
# ---------------------------------------------------------------------------

@router.post(
    "/register",
    status_code=status.HTTP_201_CREATED,
    response_model=AuthResponse
)
def register(details: RegistrationRequest):
    """רושם משתמשת חדשה, ומכניס אותה ישירות למסך הראשי."""

    email = user_repository.normalize_email(details.email)
    username = user_repository.normalize_username(details.username)

    try:
        # קריטריון קבלה 4: אין ליצור חשבון נוסף לאותה כתובת דוא"ל
        if user_repository.find_by_email(email) is not None:
            raise HTTPException(
                status_code=409,
                detail="כתובת הדוא\"ל כבר רשומה במערכת"
            )

        # שם המשתמש הוא מזהה הכניסה, ולכן הוא חייב להיות ייחודי
        if user_repository.find_by_username(username) is not None:
            raise HTTPException(
                status_code=409,
                detail="שם המשתמש כבר תפוס"
            )

        created_user = user_repository.create_user(
            full_name=details.full_name,
            username=username,
            email=email,
            password_hash=security.hash_password(details.password),
            salutation=details.salutation
        )

        if "id" not in created_user:
            created_user = (
                user_repository.find_by_email(email) or created_user
            )

    except DatabaseError as error:
        # הפרת מפתח ייחודי פירושה שהכתובת נתפסה בין הבדיקה לשמירה
        if getattr(error.__cause__, "code", None) == "23505":
            raise HTTPException(
                status_code=409,
                detail="כתובת הדוא\"ל כבר רשומה במערכת"
            ) from error

        raise HTTPException(
            status_code=500,
            detail="User registration failed"
        ) from error

    return _build_auth_response(
        created_user,
        message=salutation_text.welcome(
            details.salutation,
            details.full_name
        )
    )


# ---------------------------------------------------------------------------
# US 88 – התחברות למערכת באמצעות חשבון קיים
# ---------------------------------------------------------------------------

@router.post("/login", response_model=AuthResponse)
def login(credentials: LoginRequest):
    """מאמת שם משתמש וסיסמה, ומחזיר טוקן גישה."""

    username = user_repository.normalize_username(credentials.username)

    # חסימה זמנית לאחר ניסיונות כניסה כושלים חוזרים
    seconds_left = security.login_attempts.seconds_left_until_unblock(username)

    if seconds_left > 0:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail=(
                "החשבון נחסם זמנית בגלל ניסיונות כניסה כושלים. "
                f"יש לנסות שוב בעוד {seconds_left // 60 + 1} דקות"
            ),
            headers={"Retry-After": str(seconds_left)}
        )

    try:
        user = user_repository.find_by_username(username)

    except DatabaseError as error:
        raise HTTPException(
            status_code=500,
            detail="Database operation failed"
        ) from error

    # ההודעה זהה לשם משתמש שאינו קיים ולסיסמה שגויה, כדי לא לחשוף
    # אילו שמות משתמש רשומים במערכת.
    password_matches = user is not None and security.verify_password(
        credentials.password,
        user.get("password_hash")
    )

    if not password_matches:
        security.login_attempts.register_failure(username)

        raise HTTPException(
            status_code=401,
            detail="שם המשתמש או הסיסמה שגויים"
        )

    security.login_attempts.reset(username)

    return _build_auth_response(
        user,
        message=salutation_text.welcome(
            user.get("salutation", "female"),
            user["full_name"]
        )
    )
