"""אבטחת המערכת: טוקן גישה, זיהוי המשתמשת המחוברת והגנה על הכניסה."""

import threading
from datetime import datetime, timedelta, timezone
from typing import Optional

import bcrypt
import jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

import config
import user_repository
from errors import DatabaseError


# סכמת האימות: הטוקן נשלח בכותרת Authorization בתבנית Bearer
bearer_scheme = HTTPBearer(auto_error=False)


# ---------------------------------------------------------------------------
# סיסמאות
# ---------------------------------------------------------------------------

def hash_password(password: str) -> str:
    """מצפין סיסמה באמצעות bcrypt לפני השמירה בבסיס הנתונים."""

    return bcrypt.hashpw(
        password.encode("utf-8"),
        bcrypt.gensalt()
    ).decode("utf-8")


def verify_password(password: str, password_hash: Optional[str]) -> bool:
    """בודק האם הסיסמה שהוזנה תואמת את הסיסמה המוצפנת השמורה."""

    if not password_hash:
        return False

    try:
        return bcrypt.checkpw(
            password.encode("utf-8"),
            password_hash.encode("utf-8")
        )

    except (ValueError, TypeError):
        return False


# ---------------------------------------------------------------------------
# טוקן גישה
# ---------------------------------------------------------------------------

def create_access_token(user_id: str, email: str) -> str:
    """מייצר טוקן גישה חתום עבור משתמשת שנכנסה בהצלחה."""

    issued_at = datetime.now(timezone.utc)
    expires_at = issued_at + timedelta(
        minutes=config.ACCESS_TOKEN_EXPIRE_MINUTES
    )

    payload = {
        "sub": str(user_id),
        "email": email,
        "iat": issued_at,
        "exp": expires_at
    }

    return jwt.encode(
        payload,
        config.JWT_SECRET,
        algorithm=config.JWT_ALGORITHM
    )


def decode_access_token(token: str) -> dict:
    """מפענח ומאמת טוקן גישה, וזורק שגיאה אם אינו תקין או שפג תוקפו."""

    try:
        return jwt.decode(
            token,
            config.JWT_SECRET,
            algorithms=[config.JWT_ALGORITHM]
        )

    except jwt.ExpiredSignatureError as error:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="תוקף ההתחברות פג, יש להתחבר מחדש",
            headers={"WWW-Authenticate": "Bearer"}
        ) from error

    except jwt.PyJWTError as error:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="טוקן ההתחברות אינו תקין",
            headers={"WWW-Authenticate": "Bearer"}
        ) from error


# ---------------------------------------------------------------------------
# הגנה מפני ניסיונות כניסה חוזרים לחשבון של מישהי אחרת
# ---------------------------------------------------------------------------

class LoginAttemptTracker:
    """סופר ניסיונות כניסה כושלים וחוסם זמנית חשבון שמנסים לנחש."""

    def __init__(
        self,
        max_attempts: int = config.MAX_LOGIN_ATTEMPTS,
        block_minutes: int = config.LOGIN_BLOCK_MINUTES
    ):
        self._max_attempts = max_attempts
        self._block_period = timedelta(minutes=block_minutes)
        self._attempts: dict[str, int] = {}
        self._blocked_until: dict[str, datetime] = {}
        self._lock = threading.Lock()

    def seconds_left_until_unblock(self, email: str) -> int:
        """מחזיר כמה שניות נותרו לחסימה, או אפס אם החשבון אינו חסום."""

        with self._lock:
            blocked_until = self._blocked_until.get(email)

            if not blocked_until:
                return 0

            remaining = blocked_until - datetime.now(timezone.utc)

            if remaining.total_seconds() <= 0:
                self._blocked_until.pop(email, None)
                self._attempts.pop(email, None)

                return 0

            return int(remaining.total_seconds())

    def register_failure(self, email: str) -> None:
        """רושם ניסיון כניסה כושל, וחוסם את החשבון בהגיעו למכסה."""

        with self._lock:
            failures = self._attempts.get(email, 0) + 1
            self._attempts[email] = failures

            if failures >= self._max_attempts:
                self._blocked_until[email] = (
                    datetime.now(timezone.utc) + self._block_period
                )

    def reset(self, email: str) -> None:
        """מאפס את מונה הניסיונות לאחר כניסה מוצלחת."""

        with self._lock:
            self._attempts.pop(email, None)
            self._blocked_until.pop(email, None)


login_attempts = LoginAttemptTracker()


# ---------------------------------------------------------------------------
# זיהוי המשתמשת המחוברת
# ---------------------------------------------------------------------------

def get_current_user(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(bearer_scheme)
) -> dict:
    """מחזיר את המשתמשת המחוברת לפי הטוקן בלבד, ולא לפי פרטי הבקשה.

    כך לא ניתן לגשת לחשבון אחר על ידי שינוי הנתונים שנשלחים לשרת
    (קריטריון קבלה 6 של סיפור משתמש 88).
    """

    if credentials is None or not credentials.credentials:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="נדרשת התחברות כדי לגשת למידע זה",
            headers={"WWW-Authenticate": "Bearer"}
        )

    payload = decode_access_token(credentials.credentials)
    user_id = payload.get("sub")

    if not user_id:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="טוקן ההתחברות אינו תקין",
            headers={"WWW-Authenticate": "Bearer"}
        )

    try:
        user = user_repository.find_by_id(user_id)

    except DatabaseError as error:
        raise HTTPException(
            status_code=500,
            detail="Database operation failed"
        ) from error

    if user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="המשתמשת אינה קיימת במערכת",
            headers={"WWW-Authenticate": "Bearer"}
        )

    return user
