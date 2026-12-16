"""בדיקות תקינות של השרת ושל בסיס הנתונים."""

from fastapi import APIRouter, HTTPException

import database


router = APIRouter(prefix="/api", tags=["health"])


@router.get("/health")
def health_check():
    """בודק ששרת FastAPI עובד."""

    return {"status": "ok"}


@router.get("/db-health")
def database_health_check():
    """בודק שהשרת מצליח לפנות ל-Supabase."""

    try:
        database.get_client().table("users").select("id").limit(1).execute()

        return {
            "status": "ok",
            "database": "connected"
        }

    except Exception as error:
        print(f"Database connection failed: {error}")

        raise HTTPException(
            status_code=500,
            detail="Database connection failed"
        ) from error
