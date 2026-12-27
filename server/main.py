"""נקודת הכניסה לשרת MeetUp."""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

import config
from routers import (
    auth,
    events,
    friends,
    groups,
    health,
    invitations,
    my_events,
    my_groups,
    notifications,
    users
)


# בדיקה שכל משתני הסביבה הוגדרו לפני עליית השרת
config.validate()


app = FastAPI(
    title="MeetUp API",
    description="שרת המערכת: הרשמה, התחברות, פרופיל, חיפוש משתמשים ואירועים",
    version="2.0.0"
)


# הרשאה ללקוח React לפנות לשרת
app.add_middleware(
    CORSMiddleware,
    allow_origins=[config.CLIENT_ORIGIN],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# חיבור כל קבוצות הנתיבים לאפליקציה
app.include_router(health.router)
app.include_router(auth.router)
app.include_router(friends.router)
app.include_router(groups.router)
app.include_router(my_events.router)
app.include_router(users.router)
app.include_router(events.router)
app.include_router(my_groups.router)
app.include_router(invitations.router)
app.include_router(notifications.router)
