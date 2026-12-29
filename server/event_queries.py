"""US 132 – שליפת האירועים של המשתמשת המחוברת.

אירוע נכלל ברשימה בשני מקרים בלבד: המשתמשת מארגנת אותו, או שהיא
אישרה הזמנה אליו. הזמנה שממתינה לאישור אינה נכללת, ואירוע מבוטל
מוסתר ממוזמנות אך נשאר אצל המארגנת.
"""

from datetime import datetime, timezone
from typing import Optional

import database
from errors import DatabaseError


# נבחרות כל העמודות, כדי שפרטים שסיפורי משתמש אחרים מוסיפים
# לטבלה (מועד, מיקום, סקר) יגיעו לכרטיס בלי לשנות את הקוד כאן.
EVENT_COLUMNS = "*"


def parse_moment(value) -> Optional[datetime]:
    """מפרש תאריך מבסיס הנתונים ל-datetime עם אזור זמן, או None."""

    if not value:
        return None

    try:
        moment = datetime.fromisoformat(str(value))

    except ValueError:
        print(f"Ignoring an invalid date: {value}")

        return None

    # מועד בלי אזור זמן נחשב UTC, כמו ש-Postgres שומר אותו
    if moment.tzinfo is None:
        moment = moment.replace(tzinfo=timezone.utc)

    return moment


def final_datetime(event: dict) -> Optional[datetime]:
    """המועד הסופי של האירוע, או None אם עדיין לא נקבע לו מועד.

    המועד סופי כשהאירוע נקבע למועד יחיד, או כשסקר המועדים נסגר.
    אירוע שנמצא בשלב סקר שטרם נסגר נחשב לאירוע ללא מועד סופי,
    בהתאם לקריטריון 4 של סיפור משתמש 135.
    """

    is_final = event.get("date_mode") == "fixed" or event.get("poll_closed_at")

    if not is_final:
        return None

    return parse_moment(event.get("fixed_datetime"))


def poll_state(event: dict) -> Optional[str]:
    """מצב סקר המועדים להצגה על הכרטיס, או None כשאין סקר פתוח."""

    if event.get("date_mode") != "poll" or event.get("poll_closed_at"):
        return None

    deadline = parse_moment(event.get("poll_deadline"))

    if deadline and deadline <= datetime.now(timezone.utc):
        return "ההצבעה הסתיימה"

    return "פתוח להצבעה"


def _client():
    return database.get_client()


def accepted_event_ids(user_id: str) -> list:
    """מזהי האירועים שהמשתמשת אישרה אליהם הזמנה."""

    try:
        result = (
            _client()
            .table("event_invitations")
            .select("event_id")
            .eq("user_id", user_id)
            .eq("status", "accepted")
            .execute()
        )

    except Exception as error:
        print(f"Failed to load accepted invitations: {error}")

        raise DatabaseError("accepted_event_ids failed") from error

    return [row["event_id"] for row in (result.data or [])]


def events_organized_by(user_id: str) -> list:
    """האירועים שהמשתמשת מארגנת."""

    try:
        result = (
            _client()
            .table("events")
            .select(EVENT_COLUMNS)
            .eq("organizer_id", user_id)
            .execute()
        )

    except Exception as error:
        print(f"Failed to load organized events: {error}")

        raise DatabaseError("events_organized_by failed") from error

    return result.data or []


def event_by_id(event_id: str) -> Optional[dict]:
    """אירוע בודד לפי מזהה."""

    try:
        result = (
            _client()
            .table("events")
            .select(EVENT_COLUMNS)
            .eq("id", event_id)
            .limit(1)
            .execute()
        )

    except Exception as error:
        print(f"Failed to load event: {error}")

        raise DatabaseError("event_by_id failed") from error

    if not result.data:
        return None

    return result.data[0]


def active_events_of(user_id: str) -> list:
    """US 168 – האירועים הפעילים שאני מארגנת או שאישרתי את ההזמנה אליהם.

    ההתראות נטענות בכל מעבר מסך, ולכן האירועים נשלפים כאן בשאילתה אחת
    ולא אחד-אחד כמו ב-my_events.
    """

    events = {
        str(event["id"]): event for event in events_organized_by(user_id)
    }
    accepted_ids = accepted_event_ids(user_id)

    if accepted_ids:
        try:
            result = (
                _client()
                .table("events")
                .select(EVENT_COLUMNS)
                .in_("id", [str(event_id) for event_id in accepted_ids])
                .execute()
            )

        except Exception as error:
            print(f"Failed to load accepted events: {error}")

            raise DatabaseError("active_events_of failed") from error

        for event in result.data or []:
            events[str(event["id"])] = event

    return [
        event for event in events.values() if event.get("status") == "active"
    ]


def my_events(user_id: str) -> list:
    """מחזיר את רשימת האירועים של המשתמשת, ממוינת מהחדש לישן."""

    events = {}

    # קריטריון 1: אירועים שאני מארגנת, כולל מבוטלים
    for event in events_organized_by(user_id):
        event["is_organizer"] = True
        events[str(event["id"])] = event

    # קריטריונים 2 ו-3: אירועים שאישרתי אליהם הזמנה
    for event_id in accepted_event_ids(user_id):
        key = str(event_id)

        if key in events:
            continue

        event = event_by_id(event_id)

        # קריטריון 5: אירוע שנמחק או שאינו נגיש אינו מופיע ברשימה
        if event is None:
            continue

        # קריטריון 6: אירוע מבוטל מוסתר ממוזמנת, ונשאר אצל המארגנת
        if event.get("status") == "cancelled":
            continue

        event["is_organizer"] = False
        events[key] = event

    ordered = sorted(
        events.values(),
        key=lambda event: str(event.get("created_at") or ""),
        reverse=True
    )

    return ordered


# ---------------------------------------------------------------------------
# US 136 – הפרטים שמוצגים על כרטיס האירוע
# ---------------------------------------------------------------------------

def organizer_name(organizer_id: str) -> Optional[str]:
    """שם המארגנת, להצגה על הכרטיס."""

    try:
        result = (
            _client()
            .table("users")
            .select("id, full_name")
            .eq("id", organizer_id)
            .limit(1)
            .execute()
        )

    except Exception as error:
        print(f"Failed to load organizer: {error}")

        raise DatabaseError("organizer_name failed") from error

    if not result.data:
        return None

    return result.data[0].get("full_name")


def invitee_count(event_id: str) -> int:
    """מספר המוזמנות לאירוע."""

    try:
        result = (
            _client()
            .table("event_invitations")
            .select("id")
            .eq("event_id", event_id)
            .execute()
        )

    except Exception as error:
        print(f"Failed to count invitees: {error}")

        raise DatabaseError("invitee_count failed") from error

    return len(result.data or [])


def event_group_names(event_id: str) -> list:
    """שמות הקבוצות שהאירוע משויך אליהן."""

    try:
        links = (
            _client()
            .table("event_groups")
            .select("group_id")
            .eq("event_id", event_id)
            .execute()
        )

    except Exception as error:
        print(f"Failed to load event groups: {error}")

        raise DatabaseError("event_group_names failed") from error

    names = []

    for link in links.data or []:
        try:
            group = (
                _client()
                .table("groups")
                .select("id, name")
                .eq("id", link["group_id"])
                .limit(1)
                .execute()
            )

        except Exception as error:
            print(f"Failed to load group name: {error}")

            raise DatabaseError("event_group_names failed") from error

        if group.data:
            names.append(group.data[0].get("name"))

    return [name for name in names if name]


def card_details(event: dict) -> dict:
    """מוסיף לאירוע את הפרטים שמוצגים על הכרטיס.

    שדות שטרם נקבעו (מועד, מיקום, סקר) אינם מוצגים, בהתאם
    לקריטריון קבלה 8 של סיפור משתמש 136.
    """

    event_id = str(event["id"])

    details = dict(event)
    details["organizer_name"] = organizer_name(event["organizer_id"])
    details["invitee_count"] = invitee_count(event_id)
    details["group_names"] = event_group_names(event_id)

    # קריטריון 5: רק מועד סופי מוצג. אירוע בשלב סקר נחשב ללא מועד
    moment = final_datetime(event)
    details["scheduled_at"] = moment.isoformat() if moment else None

    # קריטריון 7: מיקום שנקבע. מיקום שטרם נקבע אינו מוצג
    details["location"] = (
        None if event.get("location_tbd") else (event.get("location") or None)
    )

    # קריטריון 6: מצב הסקר, כל עוד הסקר פתוח
    details["poll_status"] = poll_state(event)

    # קריטריון 10: עלות האירוע מוצגת גם כשפעילות התשלומים כבויה
    cost = event.get("cost")
    details["cost"] = str(cost) if cost not in (None, "") else None

    return details
