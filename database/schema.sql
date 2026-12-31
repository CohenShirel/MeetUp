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


-- ============================================================
-- Task 216 / US 114: groups, group_members – הקבוצות שאירוע משויך אליהן
-- הבלוק נמצא לפני בלוק האירועים, כי event_groups מצביעה על groups.
-- ============================================================

create table if not exists public.groups (
    id          uuid        primary key default gen_random_uuid(),
    name        text        not null check (char_length(btrim(name)) between 1 and 100),
    owner_id    bigint      not null references public.users (id) on delete cascade,
    created_at  timestamptz not null default now()
);

-- בגרסה הראשונה של הטבלה העמודה נקראה created_by. הקוד של הקבוצות
-- (routers/groups.py) שומר owner_id, ולכן מיישרים טבלה קיימת לשם הזה.
do $$
begin
    if exists (
        select 1 from information_schema.columns
        where table_schema = 'public' and table_name = 'groups' and column_name = 'created_by'
    ) and not exists (
        select 1 from information_schema.columns
        where table_schema = 'public' and table_name = 'groups' and column_name = 'owner_id'
    ) then
        alter table public.groups rename column created_by to owner_id;
    end if;
end $$;

-- עמודות התצוגה של הקבוצה (US 97)
alter table public.groups add column if not exists description text not null default '';
alter table public.groups add column if not exists icon        text not null default '👥';
alter table public.groups add column if not exists color       text not null default '#4f46e5';

-- חברות בקבוצה. בעלת הקבוצה מזוהה לפי groups.owner_id, גם בלי שורה כאן.
create table if not exists public.group_members (
    group_id   uuid        not null references public.groups (id) on delete cascade,
    user_id    bigint      not null references public.users (id) on delete cascade,
    role       text        not null default 'member' check (role in ('admin', 'member')),
    joined_at  timestamptz not null default now(),
    primary key (group_id, user_id)
);

-- ההזמנה לקבוצה (US 105) קוראת את העמודה id, שלא הייתה בגרסה הראשונה של הטבלה
alter table public.group_members add column if not exists id uuid not null default gen_random_uuid();

create index if not exists group_members_user_id_idx
    on public.group_members (user_id);

alter table public.groups        enable row level security;
alter table public.group_members enable row level security;

-- הרשאות לשרת בלבד
grant select, insert, update, delete on public.groups        to service_role;
grant select, insert, update, delete on public.group_members to service_role;


-- ============================================================
-- US 132 / US 136 – אירועים, שיוך לקבוצות והזמנות
-- הטבלאות נוצרות רק אם אינן קיימות, כדי שאפשר יהיה להריץ את
-- הקובץ שוב גם אחרי שחברות הצוות יצרו אותן בענפים שלהן.
-- המזהים של המשתמשות הם bigint, כמו users.id ב-Supabase.
-- ============================================================

create table if not exists public.events (
    id            uuid        primary key default gen_random_uuid(),
    name          text        not null check (char_length(btrim(name)) between 1 and 100),
    description   text        not null default '',
    organizer_id  bigint      not null references public.users (id) on delete cascade,
    status        text        not null default 'active' check (status in ('active', 'cancelled')),
    created_at    timestamptz not null default now(),
    updated_at    timestamptz
);

-- רשימת "האירועים שלי" נשלפת לפי המארגנת
create index if not exists events_organizer_id_idx
    on public.events (organizer_id);


-- הזמנה אישית לאירוע. רק הזמנה שאושרה מכניסה את האירוע לרשימה שלי.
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

create index if not exists event_invitations_user_id_idx
    on public.event_invitations (user_id, status);


-- שיוך אירוע לקבוצות. השיוך מוצג בכרטיס האירוע (US 136).
create table if not exists public.event_groups (
    event_id  uuid not null references public.events (id) on delete cascade,
    group_id  uuid not null references public.groups (id) on delete cascade,
    primary key (event_id, group_id)
);


-- אבטחה: הגישה לטבלאות נעשית אך ורק דרך השרת
alter table public.events            enable row level security;
alter table public.event_invitations enable row level security;
alter table public.event_groups      enable row level security;

grant select, insert, update, delete on public.events            to service_role;
grant select, insert, update, delete on public.event_invitations to service_role;
grant select, insert, update, delete on public.event_groups      to service_role;


-- ============================================================
-- התחברות בשם משתמש ובסיסמה
-- שם המשתמש הוא מזהה הכניסה, והסיסמה נשמרת מוצפנת ב-bcrypt.
-- ============================================================

alter table public.users add column if not exists username      text;
alter table public.users add column if not exists password_hash text;

-- השלמת שם משתמש לחשבונות שנוצרו לפני השינוי: החלק שלפני ה-@.
-- שתי כתובות שונות יכולות לחלוק את אותו חלק, ולכן מי שאינה הראשונה
-- מקבלת סיומת עם המזהה שלה, כדי שהשם יישאר ייחודי.
with numbered as (
    select
        id,
        split_part(email, '@', 1) as base,
        row_number() over (
            partition by lower(split_part(email, '@', 1))
            order by id
        ) as position
    from public.users
    where username is null
)
update public.users u
set username = case
        when n.position = 1 then n.base
        else n.base || '_' || u.id::text
    end
from numbered n
where u.id = n.id;


-- אם כבר קיימים שמות משתמש כפולים מהרצה קודמת, מי שאינה הראשונה
-- מקבלת סיומת ייחודית.
with duplicates as (
    select
        id,
        username,
        row_number() over (
            partition by lower(username) order by id
        ) as position
    from public.users
    where username is not null
)
update public.users u
set username = u.username || '_' || u.id::text
from duplicates d
where u.id = d.id
  and d.position > 1;


-- שם משתמש אחד לכל חשבון, ללא תלות באותיות גדולות או קטנות
create unique index if not exists users_username_unique_idx
    on public.users (lower(username));


-- הערה: חשבונות שנוצרו לפני השינוי נשארים ללא סיסמה ולכן אינם
-- יכולים להיכנס. בסביבת הפיתוח יש להירשם מחדש.


-- US 119, US 178: עמודות מיקום וסוג תיאום מועד לטבלת events
ALTER TABLE events
  ADD COLUMN IF NOT EXISTS location TEXT,
  ADD COLUMN IF NOT EXISTS location_tbd BOOLEAN NOT NULL DEFAULT FALSE,
  ADD COLUMN IF NOT EXISTS date_mode TEXT NOT NULL DEFAULT 'fixed'
    CHECK (date_mode IN ('fixed', 'poll')),
  ADD COLUMN IF NOT EXISTS fixed_datetime TIMESTAMPTZ,
  ADD COLUMN IF NOT EXISTS poll_deadline TIMESTAMPTZ;

-- US 181: טבלת אפשרויות מועד לסקר
CREATE TABLE IF NOT EXISTS event_date_options (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  event_id UUID NOT NULL REFERENCES events(id) ON DELETE CASCADE,
  option_datetime TIMESTAMPTZ NOT NULL,
  created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE INDEX IF NOT EXISTS idx_event_date_options_event_id
  ON event_date_options(event_id);

-- אבטחה: הגישה לטבלה נעשית אך ורק דרך השרת.
-- בלי ההרשאה המפורשת השרת מקבל permission denied, ואף אירוע לא נפתח.
alter table public.event_date_options enable row level security;

grant select, insert, update, delete on public.event_date_options to service_role;


-- ============================================================
-- Task 258 / US 168: notifications – התראות למשתמשת
-- user_id הוא bigint, כמו users.id ב-Supabase.
-- target_id הוא text, כי הוא מצביע על אירוע, קבוצה או בקשת חברות.
-- ============================================================

create table if not exists public.notifications (
    id          uuid        primary key default gen_random_uuid(),
    user_id     bigint      not null references public.users (id) on delete cascade,
    type        text        not null check (type in (
                                'friend_request',
                                'group_added',
                                'event_invitation',
                                'event_cancelled',
                                'event_reminder'
                            )),
    message     text        not null,
    target_id   text,
    is_read     boolean     not null default false,
    created_at  timestamptz not null default now()
);

-- רשימת ההתראות נשלפת לפי המשתמשת, מהחדשה לישנה
create index if not exists notifications_user_created_idx
    on public.notifications (user_id, created_at desc);

-- תזכורת אחת בלבד לכל משתמשת בכל אירוע
create unique index if not exists notifications_event_reminder_unique_idx
    on public.notifications (user_id, target_id)
    where type = 'event_reminder';

-- אבטחה: הגישה לטבלה נעשית אך ורק דרך השרת
alter table public.notifications enable row level security;

grant select, insert, update, delete on public.notifications to service_role;

-- ============================================================
-- Task 267 / US 179: סגירת סקר וטבלת הצבעות למועדים
-- ============================================================

alter table public.events
    add column if not exists poll_closed_at timestamptz;

create table if not exists public.event_date_votes (
    id          uuid        primary key default gen_random_uuid(),
    event_id    uuid        not null references public.events (id) on delete cascade,
    option_id   uuid        not null references public.event_date_options (id) on delete cascade,
    user_id     bigint      not null references public.users (id) on delete cascade,
    created_at  timestamptz not null default now(),
    unique (option_id, user_id)
);

create index if not exists idx_event_date_votes_event_id
    on public.event_date_votes (event_id);

create index if not exists idx_event_date_votes_option_id
    on public.event_date_votes (option_id);

-- אבטחה: הגישה לטבלה נעשית אך ורק דרך השרת
alter table public.event_date_votes enable row level security;

grant select, insert, update, delete on public.event_date_votes to service_role;

-- ============================================================
-- Task 270 / US 120: קישור Waze ידני לאירוע
-- ============================================================

alter table public.events
    add column if not exists waze_url text;