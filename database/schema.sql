-- ============================================================
-- MeetUp – סכמת בסיס הנתונים ב-Supabase
-- יש להריץ את הקובץ הזה ב-SQL Editor של פרויקט ה-Supabase
-- ============================================================

-- טבלת המשתמשים
create table if not exists public.users (
    id          uuid        primary key default gen_random_uuid(),
    full_name   text        not null,
    email       text        not null,
    salutation  text        not null default 'female',
    created_at  timestamptz not null default now()
);


-- התאמת טבלה שנוצרה בגרסה מוקדמת יותר של הפרויקט
alter table public.users add column if not exists full_name  text;
alter table public.users add column if not exists salutation text default 'female';
alter table public.users add column if not exists created_at timestamptz default now();


-- בגרסה הנוכחית ההתחברות אינה מבוססת סיסמה,
-- ולכן עמודת הסיסמה הישנה אינה חובה עוד
do $$
begin
    if exists (
        select 1
        from information_schema.columns
        where table_schema = 'public'
          and table_name = 'users'
          and column_name = 'password_hash'
    ) then
        alter table public.users alter column password_hash drop not null;
    end if;
end $$;


-- כתובת דוא"ל אחת לכל חשבון, ללא תלות באותיות גדולות או קטנות
create unique index if not exists users_email_unique_idx
    on public.users (lower(email));


-- אינדקס לחיפוש המשתמשים לפי כתובת דוא"ל (סיפור משתמש 92)
create index if not exists users_email_search_idx
    on public.users (email);


-- לשון הפנייה מוגבלת לערכים שהמערכת מכירה
do $$
begin
    if not exists (
        select 1
        from pg_constraint
        where conname = 'users_salutation_check'
    ) then
        alter table public.users
            add constraint users_salutation_check
            check (salutation in ('female', 'male'));
    end if;
end $$;


-- אבטחה: הגישה לטבלה נעשית אך ורק דרך השרת, באמצעות המפתח הסודי.
-- הפעלת RLS ללא מדיניות חוסמת גישה ישירה מהדפדפן.
alter table public.users enable row level security;

-- US 93 / Task 226 – בקשות חברות וקשרי חברות
-- המזהים הם bigint כי users.id ב-Supabase הוא bigint (לא uuid כמו בבלוק של users למעלה).
create table if not exists public.friendships (
    id          uuid        primary key default gen_random_uuid(),
    sender_id   bigint      not null references public.users(id) on delete cascade,
    receiver_id bigint      not null references public.users(id) on delete cascade,
    status      text        not null default 'pending'
                            check (status in ('pending', 'accepted', 'rejected')),
    created_at  timestamptz not null default now(),
    updated_at  timestamptz not null default now(),
    check (sender_id <> receiver_id)
);

-- זוג משתמשות מופיע פעם אחת, גם אם סדר השולחת והמקבלת התהפך.
create unique index if not exists friendships_user_pair_unique_idx
    on public.friendships (least(sender_id, receiver_id), greatest(sender_id, receiver_id));

-- אבטחה: גם הגישה לטבלה זו נעשית אך ורק דרך השרת.
alter table public.friendships enable row level security;

-- הרשאה מפורשת לשרת: ב-Supabase טבלאות חדשות אינן נחשפות עוד אוטומטית.
grant select, insert, update, delete on public.friendships to service_role;
