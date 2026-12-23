"""US 191 – כל נתיב פנימי דורש הזדהות, וזהות המשתמשת נקבעת לפי הטוקן."""

import pytest


# כל הנתיבים שמאחורי סרגל הניווט. ללא טוקן כולם מחזירים 401.
PROTECTED_ENDPOINTS = [
    ("get", "/api/users/me", None),
    ("get", "/api/users/search?email=someone@example.com", None),
    ("get", "/api/users/1", None),
    ("get", "/api/users/1/groups", None),
    ("get", "/api/groups/abc", None),
    ("post", "/api/groups", {
        "name": "קבוצה",
        "description": "",
        "icon": "👥",
        "color": "#4f46e5"
    }),
    ("post", "/api/groups/abc/invite", {"email": "someone@example.com"}),
    ("post", "/api/friends/requests", {"receiver_id": 2}),
]


# הנתיבים הציבוריים, שאינם מאחורי סרגל הניווט
PUBLIC_ENDPOINTS = [
    ("get", "/api/health"),
]


def _register_second_user(client) -> dict:
    """יוצר משתמשת נוספת ומחזיר את פרטיה ואת הטוקן שלה."""

    response = client.post(
        "/api/register",
        json={
            "full_name": "יעל ברק",
            "username": "yael",
            "password": "Password123",
            "email": "yael@example.com",
            "salutation": "female"
        }
    )

    assert response.status_code == 201

    return response.json()


@pytest.mark.parametrize("method,path,body", PROTECTED_ENDPOINTS)
def test_endpoint_requires_authentication(client, method, path, body):
    """קריטריון קבלה: בקשה ללא טוקן מוחזרת 401 ולא מגיעה לנתונים."""

    response = getattr(client, method)(path, json=body) if body else (
        getattr(client, method)(path)
    )

    assert response.status_code == 401


@pytest.mark.parametrize("method,path,body", PROTECTED_ENDPOINTS)
def test_endpoint_rejects_invalid_token(client, method, path, body):
    """קריטריון קבלה: טוקן שאינו תקין אינו מקנה גישה."""

    headers = {"Authorization": "Bearer not.a.real.token"}

    response = (
        getattr(client, method)(path, json=body, headers=headers) if body
        else getattr(client, method)(path, headers=headers)
    )

    assert response.status_code == 401


@pytest.mark.parametrize("method,path", PUBLIC_ENDPOINTS)
def test_public_endpoint_stays_open(client, method, path):
    """בדיקות התקינות נשארות פתוחות, כדי ש-docker ימשיך לנטר אותן."""

    response = getattr(client, method)(path)

    assert response.status_code == 200


def test_group_is_owned_by_the_token_user(client, auth_headers, registered_user):
    """הבעלות על קבוצה חדשה נקבעת לפי הטוקן ולא לפי גוף הבקשה."""

    response = client.post(
        "/api/groups",
        json={
            "name": "מעגל קולינריה",
            "description": "ערבי בישול",
            "icon": "🍷",
            "color": "#4f46e5"
        },
        headers=auth_headers
    )

    assert response.status_code == 201
    assert str(response.json()["owner_id"]) == registered_user["user"]["id"]


def test_cannot_create_group_for_another_user(client, auth_headers):
    """ניסיון ליצור קבוצה בשם משתמשת אחרת נדחה."""

    other_user = _register_second_user(client)

    response = client.post(
        "/api/groups",
        json={
            "name": "קבוצה",
            "description": "",
            "icon": "👥",
            "color": "#4f46e5",
            "owner_id": other_user["user"]["id"]
        },
        headers=auth_headers
    )

    assert response.status_code == 403


def test_cannot_list_groups_of_another_user(client, auth_headers):
    """ניסיון לצפות בקבוצות של משתמשת אחרת נדחה."""

    other_user = _register_second_user(client)

    response = client.get(
        f"/api/users/{other_user['user']['id']}/groups",
        headers=auth_headers
    )

    assert response.status_code == 403


def test_cannot_invite_in_the_name_of_another_user(client, auth_headers):
    """ניסיון להזמין לקבוצה בשם משתמשת אחרת נדחה."""

    other_user = _register_second_user(client)

    response = client.post(
        "/api/groups/some-group/invite",
        json={
            "email": "someone@example.com",
            "requester_id": other_user["user"]["id"]
        },
        headers=auth_headers
    )

    assert response.status_code == 403


def test_my_groups_returns_only_my_groups(client, auth_headers, registered_user):
    """רשימת הקבוצות מחזירה את הקבוצות של המשתמשת המחוברת בלבד."""

    client.post(
        "/api/groups",
        json={
            "name": "הקבוצה שלי",
            "description": "",
            "icon": "👥",
            "color": "#4f46e5"
        },
        headers=auth_headers
    )

    response = client.get(
        f"/api/users/{registered_user['user']['id']}/groups",
        headers=auth_headers
    )

    assert response.status_code == 200

    groups = response.json()

    assert len(groups) == 1
    assert groups[0]["name"] == "הקבוצה שלי"
