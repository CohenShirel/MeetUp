"""יצירת החיבור ל-Supabase וניהולו."""

import config


_client = None


def get_client():
    """מחזיר את החיבור ל-Supabase, ויוצר אותו בפעם הראשונה."""

    global _client

    if _client is None:
        # הייבוא נעשה כאן כדי שבדיקות היחידה יוכלו להחליף את החיבור
        from supabase import create_client

        config.validate()

        _client = create_client(config.SUPABASE_URL, config.SUPABASE_KEY)

    return _client


def set_client(client) -> None:
    """מחליף את החיבור, לשימוש הבדיקות בלבד."""

    global _client

    _client = client
