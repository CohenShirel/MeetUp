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

class GroupCreate(BaseModel):
    name: str = Field(min_length=1, max_length=80)
    description: str = Field(default="", max_length=500)
    icon: str = Field(min_length=1, max_length=16)
    color: str = Field(pattern=r"^#[0-9A-Fa-f]{6}$")
    owner_id: int | str

class GroupInvite(BaseModel):
    requester_id: int | str
    email: EmailStr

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

@app.post("/api/groups", status_code=status.HTTP_201_CREATED)
def create_group(group: GroupCreate):
    clean_name = group.name.strip()

    if not clean_name:
        raise HTTPException(
            status_code=422,
            detail="צריך להזין שם לקבוצה"
        )

    group_data = {
        "name": clean_name,
        "description": group.description.strip(),
        "icon": group.icon,
        "color": group.color,
        "owner_id": group.owner_id,
    }

    try:
        result = supabase.table("groups").insert(group_data).execute()

        if not result.data:
            raise HTTPException(
                status_code=500,
                detail="הקבוצה לא נשמרה"
            )

        return result.data[0]

    except HTTPException:
        raise

    except Exception as error:
        print(f"Failed to create group: {error}")
        raise HTTPException(
            status_code=500,
            detail="יצירת הקבוצה נכשלה"
        ) from error

@app.get("/api/users/{user_id}/groups")
def get_user_groups(user_id: str):
    try:
        result = (
            supabase
            .table("groups")
            .select("*")
            .eq("owner_id", user_id)
            .execute()
        )
        return result.data or []
    except Exception as error:
        print(f"Failed to load groups: {error}")
        raise HTTPException(
            status_code=500,
            detail="טעינת הקבוצות נכשלה"
        ) from error
    
@app.get("/api/groups/{group_id}")
def get_group_details(group_id: str):
        try:
            result = (
                supabase
                .table("groups")
                .select("*")
                .eq("id", group_id)
                .limit(1)
                .execute()
            )

            if not result.data:
                raise HTTPException(
                    status_code=404,
                    detail="הקבוצה לא נמצאה"
                )

            return result.data[0]

        except HTTPException:
            raise

        except Exception as error:
            print(f"Failed to load group details: {error}")
            raise HTTPException(
                status_code=500,
                detail="טעינת פרטי הקבוצה נכשלה"
            ) from error
@app.post("/api/groups/{group_id}/invite", status_code=status.HTTP_201_CREATED)
def invite_to_group(group_id: str, invite: GroupInvite):
    invite_email = str(invite.email).strip().lower()

    try:
        # 1. לבדוק שהקבוצה קיימת
        group_result = (
            supabase
            .table("groups")
            .select("id, owner_id")
            .eq("id", group_id)
            .limit(1)
            .execute()
        )
        if not group_result.data:
            raise HTTPException(status_code=404, detail="הקבוצה לא נמצאה")

        group = group_result.data[0]

        # 2. לבדוק שהמבקשת היא מנהלת הקבוצה
        if str(group["owner_id"]) != str(invite.requester_id):
            raise HTTPException(
                status_code=403,
                detail="רק מנהלת הקבוצה יכולה להזמין חברות"
            )

        # 3. לבדוק שהמשתמשת שמוזמנת רשומה במערכת
        user_result = (
            supabase
            .table("users")
            .select("id, email")
            .eq("email", invite_email)
            .limit(1)
            .execute()
        )
        if not user_result.data:
            raise HTTPException(
                status_code=404,
                detail="לא נמצאה משתמשת רשומה עם המייל הזה"
            )

        invited_user = user_result.data[0]

        # 4. למנוע הוספה כפולה
        existing_member = (
            supabase
            .table("group_members")
            .select("id")
            .eq("group_id", group_id)
            .eq("user_id", invited_user["id"])
            .limit(1)
            .execute()
        )
        if existing_member.data:
            raise HTTPException(
                status_code=409,
                detail="המשתמשת כבר חברה בקבוצה"
            )

        # 5. להוסיף את המשתמשת לטבלת חברי הקבוצה
        supabase.table("group_members").insert({
            "group_id": group_id,
            "user_id": invited_user["id"]
        }).execute()

        return {
            "message": "המשתמשת הוזמנה לקבוצה בהצלחה",
            "user": invited_user
        }

    except HTTPException:
        raise

    except Exception as error:
        print(f"Failed to invite user to group: {error}")
        raise HTTPException(
            status_code=500,
            detail="הזמנת המשתמשת נכשלה"
        ) from error