"""US 114 – בדיקות לרשימת הקבוצות שאני חברה בהן (GET /api/me/groups)."""

import database


def _register(client, full_name, email):
    response = client.post(
        "/api/register",
        json={
            "full_name": full_name,
            "username": email.split("@")[0],
            "password": "Password123",
            "email": email,
            "salutation": "female"
        }
    )

    return {"Authorization": f"Bearer {response.json()['access_token']}"}


def _user_id(client, headers):
    return client.get("/api/users/me", headers=headers).json()["id"]


def _group(name, creator_id):
    fake = database.get_client()

    return fake.table("groups").insert(
        {"name": name, "owner_id": creator_id}
    ).execute().data[0]["id"]


def _member(group_id, user_id, role):
    database.get_client().table("group_members").insert(
        {"group_id": group_id, "user_id": user_id, "role": role}
    ).execute()


def test_us114_ac1_my_groups_lists_groups_i_belong_to_with_role(
    client, auth_headers
):
    """קריטריון 1: מוצגות הקבוצות שאני חברה בהן, עם התפקיד שלי בכל אחת."""

    me = _user_id(client, auth_headers)
    managed = _group("חוג קריאה", me)
    joined = _group("חברות מהתואר", "999")
    _member(joined, me, "member")

    response = client.get("/api/me/groups", headers=auth_headers)

    assert response.status_code == 200
    assert {(g["name"], g["role"]) for g in response.json()} == {
        ("חוג קריאה", "admin"),
        ("חברות מהתואר", "member"),
    }


def test_us114_ac1_group_created_in_the_app_is_listed_once(client, auth_headers):
    """קריטריון 1: קבוצה שיצרתי (US 97) מוצעת לי בטופס האירוע, פעם אחת."""

    group_id = client.post(
        "/api/groups",
        json={"name": "חברות מהתואר", "icon": "👥", "color": "#4f46e5"},
        headers=auth_headers
    ).json()["id"]
    _member(group_id, _user_id(client, auth_headers), "member")

    response = client.get("/api/me/groups", headers=auth_headers)

    assert response.json() == [
        {"id": group_id, "name": "חברות מהתואר", "role": "admin"}
    ]


def test_us114_my_groups_excludes_groups_of_others(client, auth_headers):
    """קבוצה שאני לא חברה בה לא מופיעה ברשימה שלי."""

    other_headers = _register(client, "יעל ברק", "yael@example.com")
    other = _user_id(client, other_headers)
    _group("של יעל", other)

    response = client.get("/api/me/groups", headers=auth_headers)

    assert response.status_code == 200
    assert response.json() == []


def test_us114_my_groups_empty(client, auth_headers):
    """מקרה קצה: משתמשת בלי קבוצות מקבלת רשימה ריקה."""

    assert client.get("/api/me/groups", headers=auth_headers).json() == []


def test_us114_my_groups_requires_authentication(client):
    """דרישת אבטחה: בלי טוקן מקבלים 401."""

    assert client.get("/api/me/groups").status_code == 401
