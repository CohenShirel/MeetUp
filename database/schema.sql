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


-- ============================================================
-- US 113: events – אירועים
-- ============================================================

-- טבלת האירועים. המשתמשת שיצרה את האירוע היא המארגנת שלו.
-- organizer_id הוא bigint כי users.id ב-Supabase הוא bigint (לא uuid כמו בבלוק של users למעלה).
-- העמודה status משמשת גם את US 115 (אין עריכה של אירוע מבוטל) ואת US 116 (ביטול).
create table if not exists public.events (
    id            uuid        primary key default gen_random_uuid(),
    name          text        not null check (char_length(btrim(name)) between 1 and 100),
    description   text        not null check (char_length(btrim(description)) between 1 and 2000),
    organizer_id  bigint      not null references public.users (id) on delete cascade,
    status        text        not null default 'active' check (status in ('active', 'cancelled')),
    created_at    timestamptz not null default now(),
    updated_at    timestamptz
);

-- רשימת "האירועים שלי" נשלפת לפי המארגנת
create index if not exists events_organizer_id_idx
    on public.events (organizer_id);

-- גישה דרך השרת בלבד, כמו בטבלת המשתמשים
alter table public.events enable row level security;

-- בפרויקטים חדשים של Supabase טבלה חדשה לא מקבלת הרשאות אוטומטית.
-- השרת מתחבר עם המפתח הסודי (תפקיד השרת), ולכן נותנים הרשאות רק לו.
grant select, insert, update, delete on public.events to service_role;

-- ============================================================
-- US 114: groups, group_members, event_groups – אירוע קבוצתי
-- גרסה מינימלית של הקבוצות, כדי לאפשר שיוך אירוע לקבוצות.
-- Epic 83 (קבוצות) ירחיב את הטבלאות האלה (תיאור, הזמנות לקבוצה ועוד).
-- ============================================================

create table if not exists public.groups (
    id          uuid        primary key default gen_random_uuid(),
    name        text        not null check (char_length(btrim(name)) between 1 and 100),
    created_by  bigint      not null references public.users (id) on delete cascade,
    created_at  timestamptz not null default now()
);

-- עמודות התצוגה שכבר נוספו לטבלה ב-Supabase (Epic 83, US 97). כאן כדי שהקובץ יתאים ל-DB.
alter table public.groups add column if not exists description text not null default '';
alter table public.groups add column if not exists icon        text not null default '👥';
alter table public.groups add column if not exists color       text not null default '#4f46e5';

-- חברות בקבוצה. היוצרת מקבלת תפקיד admin (מנהלת הקבוצה).
create table if not exists public.group_members (
    group_id   uuid        not null references public.groups (id) on delete cascade,
    user_id    bigint      not null references public.users (id) on delete cascade,
    role       text        not null default 'member' check (role in ('admin', 'member')),
    joined_at  timestamptz not null default now(),
    primary key (group_id, user_id)
);

create index if not exists group_members_user_id_idx
    on public.group_members (user_id);

-- שיוך אירוע לקבוצה אחת או יותר. השיוך לא נותן גישה לאירוע (US 114 קריטריון 6).
create table if not exists public.event_groups (
    event_id  uuid not null references public.events (id) on delete cascade,
    group_id  uuid not null references public.groups (id) on delete cascade,
    primary key (event_id, group_id)
);

alter table public.groups enable row level security;
alter table public.group_members enable row level security;
alter table public.event_groups enable row level security;

-- הרשאות לשרת בלבד (ראו הבלוק של US 113)
grant select, insert, update, delete on public.groups        to service_role;
grant select, insert, update, delete on public.group_members to service_role;
grant select, insert, update, delete on public.event_groups  to service_role;


-- ============================================================
-- Task 220 / US 121: event_invitations – הזמנות לאירוע
-- הזמנה אישית של משתמשת רשומה. ההזמנה לבדה לא נותנת גישה:
-- רק הזמנה במצב accepted (US 125) פותחת את האירוע (US 126).
-- הסרת מוזמנת = מחיקת השורה, ולכן הגישה נשללת מיד (US 126 קריטריון 10).
-- ============================================================

create table if not exists public.event_invitations (
    id            uuid        primary key default gen_random_uuid(),
    event_id      uuid        not null references public.events (id) on delete cascade,
    user_id       bigint      not null references public.users (id) on delete cascade,
    invited_by    bigint      not null references public.users (id) on delete cascade,
    status        text        not null default 'pending' check (status in ('pending', 'accepted')),
    created_at    timestamptz not null default now(),
    responded_at  timestamptz,
    unique (event_id, user_id)
);

-- "ההזמנות שלי" ו"האירועים שאישרתי" מחפשים לפי user_id
create index if not exists event_invitations_user_id_idx
    on public.event_invitations (user_id);

alter table public.event_invitations enable row level security;

-- הרשאות לשרת בלבד (ראו הבלוק של US 113)
grant select, insert, update, delete on public.event_invitations to service_role;
