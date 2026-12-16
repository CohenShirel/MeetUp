"""הגדרות המערכת וקריאת משתני הסביבה."""

import os

from dotenv import load_dotenv


# קריאת משתני הסביבה מקובץ env.
load_dotenv()


# פרטי החיבור ל-Supabase
SUPABASE_URL = os.getenv("SUPABASE_URL")
SUPABASE_KEY = os.getenv("SUPABASE_KEY")

# הגדרות הטוקן (JWT) שמזהה את המשתמשת המחוברת
JWT_SECRET = os.getenv("JWT_SECRET")
JWT_ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = int(
    os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "60")
)

# הגנה מפני ניסיונות כניסה חוזרים לחשבון שאינו שלי
MAX_LOGIN_ATTEMPTS = int(os.getenv("MAX_LOGIN_ATTEMPTS", "5"))
LOGIN_BLOCK_MINUTES = int(os.getenv("LOGIN_BLOCK_MINUTES", "15"))

# לשונות הפנייה שניתן לבחור בהרשמה
SALUTATIONS = ("female", "male")

# הכתובת של אפליקציית הלקוח
CLIENT_ORIGIN = os.getenv("CLIENT_ORIGIN", "http://localhost:3000")


def validate() -> None:
    """מוודא שכל משתני הסביבה ההכרחיים הוגדרו."""

    missing = [
        name
        for name, value in (
            ("SUPABASE_URL", SUPABASE_URL),
            ("SUPABASE_KEY", SUPABASE_KEY),
            ("JWT_SECRET", JWT_SECRET),
        )
        if not value
    ]

    if missing:
        raise RuntimeError(
            "Missing environment variables: " + ", ".join(missing)
        )
