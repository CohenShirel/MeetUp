"""בדיקות לסיפור משתמש 98 / Task 232 – עדכון פרטי קבוצה."""

import uuid

import pytest


def _register(client, username):
    response = client.post(
        "/api/register",
        json={
            "full_name": f"משתמשת {username}",
            "username": username,
            "email": f"{username}@example.com",
            "password": "Password123",
            "salutation": "female"
        }
    )

    assert response.status_code == 201

    body = response.json()

    return {
        "id": body["user"]["id"],
        "headers": {"Authorization": f"Bearer {body['access_token']}"}
    }


@pytest.fixture
def users(client):
    """יוצרת הקבוצה, מנהלת נוספת, חברה רגילה ומשתמשת מחוץ לקבוצה."""

    return {
        name: _register(client, name)
        for name in ("creator", "admin", "member", "outsider")
    }


@pytest.fixture
def group_id(fake_database, users):
    """קבוצה במבנה של הטבלאות ב-Supabase: groups ו-group_members."""

    new_id = str(uuid.uuid4())

    fake_database.table("groups").insert({
        "id": new_id,
        "name": "חוג ספר",
        "description": "נפגשות פעם בחודש",
        "icon": "📚",
        "color": "#9e9cbf",
        "created_by": users["creator"]["id"]
    })

    for name, role in (
        ("creator", "admin"),
        ("admin", "admin"),
        ("member", "member"),
    ):
        fake_database.table("group_members").insert({
            "group_id": new_id,
            "user_id": users[name]["id"],
            "role": role
        })

    return new_id


def _update(client, group_id, user, changes):
    return client.patch(
        f"/api/groups/{group_id}",
        json=changes,
        headers=user["headers"]
    )


def _stored_group(fake_database, group_id):
    return next(
        row for row in fake_database.table("groups").rows
        if row["id"] == group_id
    )


@pytest.mark.parametrize(
    "changes",
    [
        {"name": "מועדון קריאה"},          # קריטריון 1
        {"description": "נפגשות כל שבוע"},  # קריטריון 2
        {"icon": "🎉"},                    # קריטריון 3
        {"color": "#1E88E5"},              # קריטריון 4
    ],
    ids=["name", "description", "icon", "color"]
)
def test_admin_updates_each_detail(client, users, group_id, changes):
    response = _update(client, group_id, users["creator"], changes)

    assert response.status_code == 200

    body = response.json()
    field, value = next(iter(changes.items()))

    assert body[field] == value


def test_partial_update_keeps_other_details(
    client, fake_database, users, group_id
):
    """שדה שלא נשלח נשאר כמו שהיה."""

    _update(client, group_id, users["creator"], {"color": "#1E88E5"})

    group = _stored_group(fake_database, group_id)

    assert group["color"] == "#1E88E5"
    assert group["name"] == "חוג ספר"
    assert group["description"] == "נפגשות פעם בחודש"
    assert group["icon"] == "📚"


def test_update_all_details_together(client, users, group_id):
    changes = {
        "name": "מועדון קריאה",
        "description": "נפגשות כל שבוע",
        "icon": "🎉",
        "color": "#1E88E5"
    }

    response = _update(client, group_id, users["creator"], changes)

    assert response.status_code == 200

    for field, value in changes.items():
        assert response.json()[field] == value


def test_name_and_description_are_trimmed(client, users, group_id):
    response = _update(
        client,
        group_id,
        users["creator"],
        {"name": "  מועדון קריאה  ", "description": "  כל שבוע  "}
    )

    assert response.json()["name"] == "מועדון קריאה"
    assert response.json()["description"] == "כל שבוע"


def test_members_see_updated_details(client, users, group_id):
    """קריטריון 6: אחרי השמירה, החברות בקבוצה רואות את הפרטים החדשים."""

    _update(
        client,
        group_id,
        users["creator"],
        {"name": "מועדון קריאה", "color": "#1E88E5"}
    )

    response = client.get(
        f"/api/groups/{group_id}",
        headers=users["member"]["headers"]
    )

    assert response.status_code == 200
    assert response.json()["name"] == "מועדון קריאה"
    assert response.json()["color"] == "#1E88E5"


def test_admin_who_did_not_create_the_group_can_update(
    client, users, group_id
):
    """קריטריון 8: חברה בתפקיד מנהלת רשאית לערוך."""

    response = _update(client, group_id, users["admin"], {"icon": "🎉"})

    assert response.status_code == 200
    assert response.json()["icon"] == "🎉"


@pytest.mark.parametrize("name", ["member", "outsider"])
def test_non_admin_cannot_update(
    client, fake_database, users, group_id, name
):
    """קריטריונים 7 ו-8: חברה רגילה או משתמשת מחוץ לקבוצה נדחות."""

    response = _update(client, group_id, users[name], {"name": "נפרץ"})

    assert response.status_code == 403
    assert response.json()["detail"] == (
        "רק מנהלת הקבוצה יכולה לערוך את פרטי הקבוצה"
    )
    assert _stored_group(fake_database, group_id)["name"] == "חוג ספר"


def test_update_requires_authentication(client, fake_database, group_id):
    response = client.patch(
        f"/api/groups/{group_id}",
        json={"name": "נפרץ"}
    )

    assert response.status_code == 401
    assert _stored_group(fake_database, group_id)["name"] == "חוג ספר"


def test_unknown_group_is_not_found(client, users):
    response = _update(
        client, str(uuid.uuid4()), users["creator"], {"name": "חדש"}
    )

    assert response.status_code == 404


def test_invalid_group_id_is_rejected(client, users):
    response = _update(client, "not-a-uuid", users["creator"], {"name": "x"})

    assert response.status_code == 422


@pytest.mark.parametrize(
    "changes",
    [
        {},
        {"name": "   "},
        {"name": ""},
        {"name": "א" * 81},
        {"color": "blue"},
        {"color": "#12345"},
        {"icon": ""},
        {"description": "א" * 501},
    ],
    ids=[
        "empty", "blank-name", "empty-name", "long-name",
        "color-word", "short-color", "empty-icon", "long-description"
    ]
)
def test_invalid_details_are_rejected(
    client, fake_database, users, group_id, changes
):
    response = _update(client, group_id, users["creator"], changes)

    assert response.status_code == 422
    assert _stored_group(fake_database, group_id)["name"] == "חוג ספר"
