"""חיקוי פשוט של לקוח Supabase, לשימוש בדיקות היחידה."""

import uuid
from datetime import datetime, timezone


class FakeResponse:
    """תשובה בעלת אותו מבנה כמו תשובת Supabase האמיתית."""

    def __init__(self, data):
        self.data = data


class FakeQuery:
    """בונה שאילתה המחקה את שרשור הפקודות של Supabase."""

    def __init__(self, rows, update_values=None):
        self._rows = rows
        self._columns = None
        self._filters = []
        self._limit = None
        self._order = None
        self._in_filters = []
        self._null_columns = []
        self._update_values = update_values

    def select(self, columns="*"):
        self._columns = columns
        return self

    def eq(self, column, value):
        self._filters.append((column, value))
        return self

    def in_(self, column, values):
        allowed = {str(value) for value in values}
        self._in_filters.append((column, allowed))
        return self

    def is_(self, column, value):
        # המערכת משתמשת רק ב-is null
        assert value is None
        self._null_columns.append(column)
        return self

    def order(self, column, desc=False):
        self._order = (column, desc)
        return self

    def limit(self, count):
        self._limit = count
        return self

    def _project(self, row):
        if not self._columns or self._columns == "*":
            return dict(row)

        names = [name.strip() for name in self._columns.split(",")]

        return {name: row.get(name) for name in names}

    def execute(self):
        matches = [
            row
            for row in self._rows
            if all(
                str(row.get(column)) == str(value)
                for column, value in self._filters
            )
            and all(
                str(row.get(column)) in allowed
                for column, allowed in self._in_filters
            )
            and all(
                row.get(column) is None for column in self._null_columns
            )
        ]

        if self._order is not None:
            column, desc = self._order
            matches = sorted(
                matches,
                key=lambda row: str(row.get(column) or ""),
                reverse=desc
            )

        if self._limit is not None:
            matches = matches[:self._limit]

        # עדכון שורות קיימות, כמו update() של Supabase
        if self._update_values is not None:
            for row in matches:
                row.update(self._update_values)

            return FakeResponse([dict(row) for row in matches])

        return FakeResponse([self._project(row) for row in matches])


class FakeDelete(FakeQuery):
    """מחיקת שורות שעומדות בתנאי, כמו delete().eq(...) ב-Supabase.

    שימו לב: אין כאן on delete cascade כמו ב-Postgres.
    """

    def execute(self):
        response = super().execute()
        ids = {row["id"] for row in response.data}

        self._rows[:] = [row for row in self._rows if row.get("id") not in ids]

        return response


class FakeTable:
    """טבלה המחזיקה את השורות בזיכרון."""

    def __init__(self, rows, numeric_ids=False):
        self.rows = rows
        self._numeric_ids = numeric_ids

    def select(self, columns="*"):
        return FakeQuery(self.rows).select(columns)

    def update(self, values):
        return FakeQuery(self.rows, update_values=values)

    def delete(self):
        return FakeDelete(self.rows).select("*")

    def insert(self, values):
        # כמו ב-Supabase: אפשר להוסיף שורה אחת או רשימת שורות
        batch = values if isinstance(values, list) else [values]
        inserted = []

        for value in batch:
            row = dict(value)

            row.setdefault(
                "id",
                len(self.rows) + 1 if self._numeric_ids else str(uuid.uuid4())
            )
            row.setdefault(
                "created_at",
                datetime.now(timezone.utc).isoformat()
            )

            self.rows.append(row)
            inserted.append(row)

        return FakeQuery(inserted).select("*")


class FakeSupabaseClient:
    """לקוח מזויף המחזיק טבלאות בזיכרון."""

    def __init__(self):
        self.tables = {"users": FakeTable([], numeric_ids=True)}

    def table(self, name):
        if name not in self.tables:
            self.tables[name] = FakeTable([])

        return self.tables[name]
