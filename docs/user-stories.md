# מימוש סיפורי המשתמש – מיפוי קריטריוני קבלה

המסמך מקשר בין קריטריוני הקבלה שהוגדרו ב-Azure DevOps לבין המימוש בקוד ולבדיקות שמוודאות אותו.

---

## US 88 – התחברות למערכת באמצעות חשבון קיים (תגית: SECURITY)

> כמשתמשת רשומה, אני רוצה להתחבר למערכת באמצעות שם המשתמש וכתובת האימייל שלי, כדי לגשת לחשבון האישי שלי ולמידע השמור בו.

| # | קריטריון קבלה | מימוש | בדיקה |
|---|---|---|---|
| 1 | שדות להזנת שם משתמש וכתובת אימייל | `client/src/components/AuthScreen.js` | — |
| 2 | בדיקה שהפרטים תואמים לחשבון קיים | `server/routers/auth.py` → `login` | `test_login_with_matching_details` |
| 3 | פרטים תקינים מעבירים למסך הראשי | השרת מחזיר `access_token`, והקליינט עובר למסך הראשי | `test_login_with_matching_details` |
| 4 | פרטים שגויים או חשבון שאינו קיים – הודעת שגיאה | שגיאה 401 עם הודעה בעברית | `test_login_with_wrong_name_is_rejected`, `test_login_with_unknown_account_is_rejected` |
| 5 | המסך הראשי מחובר למשתמשת שהתחברה | `client/src/App.js` מציג את ברכת הכניסה ואת נתוני החשבון | — |
| 6 | לא ניתן לגשת לחשבון אחר על ידי שינוי פרטי הבקשה | הזהות נקבעת מהטוקן בלבד – `server/security.py` → `get_current_user` | `test_profile_of_another_user_is_rejected`, `test_profile_rejects_invalid_token` |

**דרישות איכות נוספות (SECURITY):** חסימה זמנית לאחר חמישה ניסיונות כושלים (`test_login_is_blocked_after_repeated_failures`), הודעת שגיאה אחידה שאינה חושפת אילו כתובות רשומות, ותוקף מוגבל לטוקן (`test_expired_token_is_rejected`).

---

## US 89 – יצירת חשבון משתמש חדש

> כמשתמשת חדשה במערכת, אני רוצה להירשם באמצעות הזנת שם מלא, כתובת דוא"ל ובחירת לשון פנייה, כדי שאוכל ליצור חשבון אישי ולהשתמש בשירותי MeetUp.

| # | קריטריון קבלה | מימוש | בדיקה |
|---|---|---|---|
| 1 | טופס הרשמה עם שם מלא, לשון פנייה ודוא"ל | `AuthScreen.js`, `server/models.py` → `RegistrationRequest` | `test_register_rejects_unknown_salutation` |
| 2 | לא ניתן להשלים הרשמה ללא השדות הנדרשים | אימות בקליינט ובשרת | `test_register_requires_all_fields` |
| 3 | בדיקת תקינות כתובת הדוא"ל | `EmailStr` של Pydantic | `test_register_rejects_invalid_email` |
| 4 | בדיקה שלא קיים חשבון לאותה כתובת | `server/routers/auth.py` → `register` + אינדקס ייחודי ב-`database/schema.sql` | `test_register_rejects_duplicate_email` |
| 5 | הרשמה מוצלחת יוצרת חשבון ומעבירה למסך הראשי | השרת מחזיר `201` עם טוקן גישה | `test_register_creates_new_account` |
| 6 | פרטים שגויים או כתובת קיימת – הודעת שגיאה | שגיאות `409` ו-`422` עם הודעה בעברית | `test_register_rejects_duplicate_email` |

---

## US 90 – צפייה בפרופיל המשתמש (תגית: SECURITY)

> כמשתמשת במערכת, אני רוצה לצפות בפרטים האישיים שלי, כדי שאוכל לראות את המידע המשויך לחשבון שלי.

| # | קריטריון קבלה | מימוש | בדיקה |
|---|---|---|---|
| 1 | גישה לפרופיל מתוך תפריט המשתמש | `client/src/components/UserMenu.js`, הנפתח מראש העמוד | — |
| 2 | הצגת שם המשתמש וכתובת הדוא"ל | `server/routers/users.py` → `get_my_profile` | `test_profile_shows_own_details` |
| 3 | הצגת לשון הפנייה שנבחרה | `server/salutation.py` → `label` | `test_profile_shows_own_details` |
| 4 | מוצגים הפרטים של המשתמשת המחוברת בלבד | הפרטים נשלפים לפי מזהה הטוקן | `test_profile_shows_own_details` |
| 5 | ניסיון לגשת לפרופיל של משתמשת אחרת יידחה | `GET /api/users/{id}` מחזיר `403` כשהמזהה אינו של המשתמשת המחוברת | `test_profile_of_another_user_is_rejected`, `test_own_profile_by_id_is_allowed` |

---

## US 92 – חיפוש משתמשים

> כמשתמשת במערכת, אני רוצה לחפש משתמשים לפי כתובת דוא"ל, כדי שאוכל למצוא אנשים שאיתם ארצה ליצור קשר במערכת.

| # | קריטריון קבלה | מימוש | בדיקה |
|---|---|---|---|
| 1 | הזנת כתובת דוא"ל לחיפוש | `client/src/components/UserSearch.js`, אימות הכתובת בשרת | `test_search_rejects_invalid_email` |
| 2 | הצגת המשתמשת אם נמצא חשבון מתאים | `server/routers/users.py` → `search_users` | `test_search_finds_existing_user` |
| 3 | הודעה מתאימה כשלא נמצאה משתמשת | תשובה עם `found: false` והודעה בעברית | `test_search_returns_message_when_not_found` |
| 4 | לא ניתן לחפש את החשבון של עצמי | השוואה מול כתובת המשתמשת המחוברת, שגיאה `400` | `test_search_rejects_own_account` |

החיפוש מוגן בטוקן (`test_search_requires_authentication`), ומשתמש באינדקס על עמודת הדוא"ל לזמן תגובה קצר.

---

## התאמה לאב הטיפוס

אב הטיפוס שנבנה ב-Google AI Studio נבדק מסך-מסך, והמימוש יושר אליו:

- **לשון פנייה** – שתי אפשרויות בלבד: "אישה (לשון נקבה)" ו"גבר (לשון זכר)".
- **סדר השדות בהרשמה** – שם מלא, לשון פנייה, כתובת דוא"ל, ולאחריהם הכפתור "הרשמה והמשך".
- **מסך הכניסה** – מעבר בין "כניסה לחשבון" ל"הרשמה חדשה" בשתי לשוניות, וכפתור "כניסה למערכת".
- **הפרופיל** – נפתח מתפריט המשתמשת שבראש העמוד, ומציג שם, תווית לשון הפנייה וכתובת הדוא"ל.
- **החיפוש** – מסך ייעודי המחפש משתמשת לפי כתובת דוא"ל מלאה.

הבדל אחד נותר במכוון: באב הטיפוס מסך הכניסה מבקש כתובת דוא"ל בלבד, ואילו קריטריון קבלה 1 של סיפור משתמש 88 מחייב גם שדה שם משתמש. המימוש הולך לפי קריטריוני הקבלה ומבקש שם מלא וכתובת דוא"ל, כך שהכניסה גם מאמתת שני פרטים ולא אחד.

## התאמה בין הקוד שבגיט לקריטריוני הקבלה

הגרסה הקודמת של השרת מימשה הרשמה והתחברות מבוססות סיסמה עם bcrypt. קריטריוני הקבלה של סיפורי המשתמש 88 ו-89, וכך גם אב הטיפוס, מגדירים הרשמה עם שם מלא, דוא"ל ולשון פנייה, והתחברות עם שם מלא ודוא"ל בלבד. לכן הוסרה הסיסמה מהמימוש, ועמודת `password_hash` בבסיס הנתונים הפכה לאופציונלית כדי לשמור על תאימות לנתונים קיימים.

מאחר שההתחברות אינה כוללת סוד, האבטחה נשענת על טוקן חתום עם תוקף מוגבל, חסימת ניסיונות כניסה חוזרים, והגבלת הפרופיל לבעלת החשבון. הוספת סיסמה או קוד חד-פעמי לדוא"ל היא מועמדת טבעית לסיפור משתמש אבטחה בספרינט הבא.

---

## עבודה בגיט מול Azure Boards

לכל סיפור משתמש ענף משלו, וכל commit כולל את מזהה פריט העבודה:

```bash
git checkout -b feature/89-register
git commit -m "Add user registration endpoint AB#89"

git checkout -b feature/88-login
git commit -m "Add login with full name and email AB#88"

git checkout -b feature/90-profile
git commit -m "Add profile endpoint restricted to the account owner AB#90"

git checkout -b feature/92-user-search
git commit -m "Add user search by email AB#92"
```

בתיאור ה-Pull Request יש לכתוב `Fixes AB#<מספר>` כדי שפריט העבודה יעבור אוטומטית לסטטוס Done בעת המיזוג.
