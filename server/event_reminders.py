"""US 168 קריטריון 4 – תזכורת לאירוע שמתקיים ב-24 השעות הקרובות.

התזכורות נוצרות בזמן טעינת ההתראות, ולכן אין צורך בתהליך רקע.
"""

from datetime import datetime, timedelta, timezone
from typing import Optional

import event_queries
import notification_repository


REMINDER_WINDOW = timedelta(hours=24)


def _final_datetime(event: dict) -> Optional[datetime]:
    """המועד הסופי של האירוע, או None אם עוד לא נקבע.

    המועד סופי כשהאירוע במועד קבוע, או כשהסקר נסגר (poll_closed_at).
    """

    is_final = event.get("date_mode") == "fixed" or event.get("poll_closed_at")

    if not is_final or not event.get("fixed_datetime"):
        return None

    try:
        moment = datetime.fromisoformat(str(event["fixed_datetime"]))

    except ValueError:
        print(f"Skipping reminder, invalid event time: {event['id']}")

        return None

    # מועד בלי אזור זמן נחשב UTC, כמו ש-Postgres שומר אותו
    if moment.tzinfo is None:
        moment = moment.replace(tzinfo=timezone.utc)

    return moment


def create_missing(user_id: str, notifications: list[dict]) -> bool:
    """יוצר תזכורות שחסרות ברשימת ההתראות, ומחזיר האם נוספה תזכורת.

    תזכורת אחת לכל אירוע: אירוע שכבר יש לו תזכורת ברשימה מדולג, ובשתי
    טעינות במקביל ה-unique בטבלה חוסם את השנייה.
    כישלון נרשם ללוג בלבד, כדי שרשימת ההתראות תיטען בכל מקרה.
    """

    reminded_ids = {
        notification["target_id"]
        for notification in notifications
        if notification["type"] == "event_reminder"
    }
    now = datetime.now(timezone.utc)
    created = False

    try:
        for event in event_queries.active_events_of(str(user_id)):
            event_id = str(event["id"])

            if event_id in reminded_ids:
                continue

            moment = _final_datetime(event)

            if moment is None or not now <= moment <= now + REMINDER_WINDOW:
                continue

            notification_repository.notify(
                user_id=user_id,
                type="event_reminder",
                message=(
                    f"תזכורת: האירוע \"{event['name']}\" "
                    "מתקיים ב-24 השעות הקרובות"
                ),
                target_id=event_id
            )
            created = True

    except Exception as error:
        print(f"Failed to create event reminders: {error}")

    return created
