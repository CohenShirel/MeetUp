"""לשון הפנייה שנבחרה בהרשמה, והטקסטים הנגזרים ממנה."""

# התיאור המלא, כפי שמוצג בטופס ההרשמה
OPTIONS = {
    "female": "אישה (לשון נקבה)",
    "male": "גבר (לשון זכר)"
}

# התיאור הקצר, כפי שמוצג בתפריט המשתמש
LABELS = {
    "female": "לשון נקבה",
    "male": "לשון זכר"
}

# התווית שמוצגת לצד שם המשתמשת
BADGES = {
    "female": "אישה",
    "male": "גבר"
}


def label(user_salutation: str) -> str:
    """מחזיר את שם לשון הפנייה לתצוגה בפרופיל."""

    return LABELS.get(user_salutation, LABELS["female"])


def badge(user_salutation: str) -> str:
    """מחזיר את התווית הקצרה שמוצגת לצד השם."""

    return BADGES.get(user_salutation, BADGES["female"])


def welcome(user_salutation: str, full_name: str) -> str:
    """מנסח ברכת כניסה בלשון הפנייה שנבחרה."""

    first_name = str(full_name).split()[0] if full_name else ""

    greeting = "ברוך הבא" if user_salutation == "male" else "ברוכה הבאה"

    if first_name:
        return f"{greeting} ל-MeetUp, {first_name}"

    return f"{greeting} ל-MeetUp"


def pick(user_salutation: str, female: str, male: str) -> str:
    """US 91 – בוחר את הניסוח שמתאים ללשון הפנייה שנבחרה.

    ברירת המחדל היא לשון נקבה, כמו בשאר המודול.
    """

    return male if user_salutation == "male" else female
