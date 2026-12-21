"""סיפורי משתמש 90 ו-92: צפייה בפרופיל האישי וחיפוש משתמשים."""

from email_validator import EmailNotValidError, validate_email
from fastapi import APIRouter, Depends, HTTPException, Query, status

import salutation as salutation_text
import user_repository
from errors import DatabaseError
from models import Profile, SalutationUpdate, SearchResponse, SearchResult
from security import get_current_user


router = APIRouter(prefix="/api/users", tags=["users"])


# ---------------------------------------------------------------------------
# US 90 – צפייה בפרופיל המשתמש
# ---------------------------------------------------------------------------

@router.get("/me", response_model=Profile)
def get_my_profile(current_user: dict = Depends(get_current_user)):
    """מחזיר את פרטי הפרופיל של המשתמשת המחוברת בלבד."""

    user_salutation = current_user.get("salutation", "female")

    return Profile(
        id=str(current_user["id"]),
        full_name=current_user["full_name"],
        username=current_user.get("username", ""),
        email=current_user["email"],
        salutation=user_salutation,
        salutation_label=salutation_text.label(user_salutation),
        salutation_badge=salutation_text.badge(user_salutation),
        created_at=(
            str(current_user["created_at"])
            if current_user.get("created_at")
            else None
        )
    )


# ---------------------------------------------------------------------------
# US 92 – חיפוש משתמשים לפי כתובת דוא"ל
# ---------------------------------------------------------------------------

@router.get("/search", response_model=SearchResponse)
def search_users(
    email: str = Query(
        ...,
        min_length=3,
        max_length=254,
        description="כתובת הדוא\"ל של המשתמשת המבוקשת"
    ),
    current_user: dict = Depends(get_current_user)
):
    """מחפש משתמשת לפי כתובת דוא\"ל מדויקת, למעט החשבון של המחפשת."""

    requested_email = user_repository.normalize_email(email)

    # קריטריון קבלה 1: הכתובת שהוזנה חייבת להיות תקינה
    try:
        validate_email(requested_email, check_deliverability=False)

    except EmailNotValidError as error:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="כתובת הדוא\"ל שהוזנה אינה תקינה"
        ) from error

    # קריטריון קבלה 4: אין לחפש את החשבון של עצמי
    own_email = user_repository.normalize_email(current_user["email"])

    if requested_email == own_email:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="לא ניתן לחפש את החשבון שלך"
        )

    try:
        user = user_repository.find_by_email(requested_email)

    except DatabaseError as error:
        raise HTTPException(
            status_code=500,
            detail="Database operation failed"
        ) from error

    # קריטריון קבלה 3: הודעה מתאימה כאשר לא נמצאה משתמשת
    if user is None:
        return SearchResponse(
            query=requested_email,
            found=False,
            message="לא נמצאה משתמשת עם כתובת הדוא\"ל הזו"
        )

    # קריטריון קבלה 2: הצגת המשתמשת שנמצאה
    return SearchResponse(
        query=requested_email,
        found=True,
        message="נמצאה משתמשת מתאימה",
        result=SearchResult(
            id=str(user["id"]),
            full_name=user["full_name"],
            email=user["email"]
        )
    )


# ---------------------------------------------------------------------------
# US 90 – ניסיון לצפות בפרופיל של משתמשת אחרת נדחה
# ---------------------------------------------------------------------------

@router.get("/{user_id}", response_model=Profile)
def get_user_profile(
    user_id: str,
    current_user: dict = Depends(get_current_user)
):
    """מחזיר פרופיל לפי מזהה, רק אם הוא שייך למשתמשת המחוברת."""

    # קריטריון קבלה 5: הפרופיל נגיש לבעלת החשבון בלבד
    if str(user_id) != str(current_user["id"]):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="אין הרשאה לצפות בפרופיל של משתמשת אחרת"
        )

    return get_my_profile(current_user=current_user)


# ---------------------------------------------------------------------------
# US 91 – בחירת לשון פנייה והתאמה אישית
# ---------------------------------------------------------------------------

@router.patch("/me/salutation", response_model=Profile)
def update_my_salutation(
    update: SalutationUpdate,
    current_user: dict = Depends(get_current_user)
):
    """שומר את לשון הפנייה שהמשתמשת בחרה לעצמה בלבד."""

    try:
        updated_user = user_repository.update_salutation(
            user_id=str(current_user["id"]),
            salutation=update.salutation
        )

    except DatabaseError as error:
        raise HTTPException(
            status_code=500,
            detail="Database operation failed"
        ) from error

    if updated_user is None:
        raise HTTPException(
            status_code=404,
            detail="המשתמשת לא נמצאה"
        )

    return get_my_profile(current_user=updated_user)
