# מדריך הכנסת הקוד לגיט – 4 קומיטים

נקודת הפתיחה: הענף `main` נמצא בקומיט `f1eeb79` ("feat: add full-stack authentication app"), ואין בו קומיטים נוספים או ענפים אחרים. כל הקבצים כבר הועתקו לתיקיית הפרויקט, ולכן נשאר רק לחלק אותם לקומיטים ולדחוף.

כל קומיט מקושר לסיפור המשתמש שלו ב-Azure באמצעות `AB#<מספר>`, נפתח בענף נפרד, ונכנס ל-main דרך Pull Request.

| יום | ענף | סיפור משתמש | מה נכנס |
|---|---|---|---|
| 1 | `feature/89-register` | 89 – יצירת חשבון משתמש חדש | תשתית השרת, סכמת בסיס הנתונים, נתיב ההרשמה, עיצוב הקליינט |
| 2 | `feature/88-login` | 88 – התחברות למערכת | שכבת האבטחה, טוקן הגישה, מסך הכניסה והבדיקות שלו |
| 3 | `feature/90-profile` | 90 – צפייה בפרופיל המשתמש | נתיבי הפרופיל, תפריט המשתמשת והבדיקות שלו |
| 4 | `feature/92-user-search` | 92 – חיפוש משתמשים | מסך החיפוש, השלמת הבדיקות והתיעוד |
| 5 | — | — | מיזוג ה-PR האחרון, הרצת כל הבדיקות, עדכון סטטוס פריטי העבודה |

---

## לפני הקומיט הראשון

```powershell
cd C:\projects\MeetUp
git status
```

`.env.example` מופיע כ-modified כי הוא עודכן ונוספו לו `JWT_SECRET` והערות. זה שינוי רצוי והוא נכנס בקומיט הראשון.

אם git מתלונן על סיומות שורה (LF/CRLF), זו אזהרה בלבד. אפשר להשתיק אותה:

```powershell
git config core.autocrlf true
```

ולבסוף — לוודא ש-`.env` האמיתי לא נכנס בטעות:

```powershell
git check-ignore -v .env
```

הפקודה צריכה להדפיס שהקובץ מוחרג על ידי `.gitignore`.

---

## יום 1 – הרשמה ותשתית (AB#89)

```powershell
git checkout main
git pull
git checkout -b feature/89-register

git add .gitignore .env.example database/schema.sql `
        server/config.py server/database.py server/errors.py `
        server/models.py server/salutation.py server/user_repository.py `
        server/main.py server/requirements.txt server/requirements-dev.txt `
        server/pytest.ini server/routers/__init__.py server/routers/health.py `
        server/routers/auth.py server/tests/__init__.py `
        server/tests/conftest.py server/tests/fake_supabase.py `
        client/src/api.js client/src/styles.js `
        client/src/components/Logo.js client/src/components/Avatar.js

git commit -m "Add project infrastructure and user registration AB#89"
git push -u origin feature/89-register
```

ב-Pull Request: כותרת `Add user registration`, ובתיאור `Fixes AB#89`.

> הסימן ` (backtick) בסוף שורה הוא המשך שורה ב-PowerShell. אם את עובדת ב-Git Bash, יש להחליף אותו ב-`\`.

## יום 2 – התחברות ואבטחה (AB#88)

```powershell
git checkout main; git pull
git checkout -b feature/88-login

git add server/security.py server/tests/test_auth.py `
        client/src/components/AuthScreen.js client/src/App.js

git commit -m "Add login with full name and email, access token and login protection AB#88"
git push -u origin feature/88-login
```

בתיאור ה-PR: `Fixes AB#88`.

## יום 3 – פרופיל המשתמשת (AB#90)

```powershell
git checkout main; git pull
git checkout -b feature/90-profile

git add server/routers/users.py client/src/components/UserMenu.js `
        server/tests/test_users.py

git commit -m "Add profile endpoint restricted to the account owner AB#90"
git push -u origin feature/90-profile
```

בתיאור ה-PR: `Fixes AB#90`.

## יום 4 – חיפוש משתמשים (AB#92)

```powershell
git checkout main; git pull
git checkout -b feature/92-user-search

git add client/src/components/UserSearch.js README.md docs/

git commit -m "Add user search by email AB#92"
git push -u origin feature/92-user-search
```

בתיאור ה-PR: `Fixes AB#92`.

## יום 5 – סגירה

```powershell
git checkout main; git pull
cd server
pytest
```

צריך להתקבל `21 passed`. אחר כך: מיזוג ה-PR האחרון, עדכון פריטי העבודה ב-Azure ל-Resolved או Closed, ורישום שעות העבודה בפועל במשימות.

---

## הערות חשובות

- **קבצים שמשרתים שני סיפורים.** `server/routers/auth.py` מכיל גם הרשמה וגם התחברות, ו-`server/routers/users.py` מכיל גם פרופיל וגם חיפוש. בחלוקה שלמעלה כל קובץ נכנס בקומיט של הסיפור שעבורו נכתב. לדיוק ברמת השורות אפשר `git add -p`.
- **סדר ההרצה.** המערכת עולה מקומיט 2 ואילך, כי `server/security.py` נכנס בו. אם חשוב שגם הקומיט הראשון ירוץ, אפשר לצרף אליו את `server/security.py` ולכתוב בהודעה `AB#89 AB#88`.
- **קישור הענף למשימה.** עדיף לפתוח כל ענף מתוך פריט העבודה ב-Azure (Development ← Create a GitHub branch). התחביר `AB#<מספר>` בהודעת הקומיט עובד בכל מקרה.
- **`.env` לא עולה לגיט.** כל אחת מחברות הצוות מייצרת לעצמה עותק לפי `.env.example`, ואת `JWT_SECRET` כדאי לשתף ביניכן כדי שתעבדו מול אותם טוקנים.
- **לפני הדחיפה הראשונה** יש להריץ את `database/schema.sql` ב-Supabase, אחרת הקוד החדש ייפול על עמודות חסרות.
