import os

import bcrypt
from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, EmailStr, Field
from supabase import Client, create_client


# קריאת משתני הסביבה
load_dotenv()

supabase_url = os.getenv("SUPABASE_URL")
supabase_key = os.getenv("SUPABASE_KEY")

if not supabase_url or not supabase_key:
    raise RuntimeError("Supabase environment variables are missing")


# יצירת חיבור ל-Supabase
supabase: Client = create_client(supabase_url, supabase_key)


# יצירת אפליקציית FastAPI
app = FastAPI(title="MeetUp API")


# הרשאה ללקוח React לפנות לשרת
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# מבנה המידע שנקבל בהרשמה ובכניסה
class UserCredentials(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8, max_length=72)


# בדיקה ששרת FastAPI עובד
@app.get("/api/health")
def health_check():
    return {"status": "ok"}


# בדיקה שהשרת מצליח לפנות ל-Supabase
@app.get("/api/db-health")
def database_health_check():
    try:
        supabase.table("users").select("id").limit(1).execute()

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


# הרשמת משתמש חדש
@app.post("/api/register", status_code=status.HTTP_201_CREATED)
def register(credentials: UserCredentials):
    email = str(credentials.email).strip().lower()
    password = credentials.password

    try:
        existing_user = (
            supabase
            .table("users")
            .select("id")
            .eq("email", email)
            .limit(1)
            .execute()
        )

    except Exception as error:
        print(f"Failed to check existing user: {error}")

        raise HTTPException(
            status_code=500,
            detail="Database operation failed"
        ) from error

    if existing_user.data:
        raise HTTPException(
            status_code=409,
            detail="המייל כבר רשום במערכת"
        )

    password_hash = bcrypt.hashpw(
        password.encode("utf-8"),
        bcrypt.gensalt()
    ).decode("utf-8")

    try:
        supabase.table("users").insert({
            "email": email,
            "password_hash": password_hash
        }).execute()

    except Exception as error:
        print(f"Failed to create user: {error}")

        if getattr(error, "code", None) == "23505":
            raise HTTPException(
                status_code=409,
                detail="המייל כבר רשום במערכת"
            ) from error

        raise HTTPException(
            status_code=500,
            detail="User registration failed"
        ) from error

    return {
        "message": "ההרשמה הושלמה בהצלחה"
    }


# כניסת משתמש קיים
@app.post("/api/login")
def login(credentials: UserCredentials):
    email = str(credentials.email).strip().lower()
    password = credentials.password

    try:
        result = (
            supabase
            .table("users")
            .select("id, email, password_hash")
            .eq("email", email)
            .limit(1)
            .execute()
        )

    except Exception as error:
        print(f"Failed to find user: {error}")

        raise HTTPException(
            status_code=500,
            detail="Database operation failed"
        ) from error

    if not result.data:
        raise HTTPException(
            status_code=401,
            detail="מייל או סיסמה שגויים"
        )

    user = result.data[0]

    password_matches = bcrypt.checkpw(
        password.encode("utf-8"),
        user["password_hash"].encode("utf-8")
    )

    if not password_matches:
        raise HTTPException(
            status_code=401,
            detail="מייל או סיסמה שגויים"
        )

    return {
        "message": "הכניסה הושלמה בהצלחה",
        "user": {
            "id": user["id"],
            "email": user["email"]
        }
    }
