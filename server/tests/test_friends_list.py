"""בדיקות לסיפור משתמש 96 / Task 230 – קבלת רשימת החברים."""

import pytest


SEND_URL = "/api/friends/requests"
FRIENDS_URL = "/api/friends"


def _register(client, full_name, username):
    response = client.post(
        "/api/register",
        json={
            "full_name": full_name,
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


def _send(client, sender, receiver):
    response = client.post(
        SEND_URL,
        json={"receiver_id": receiver["id"]},
        headers=sender["headers"]
    )

    assert response.status_code == 201

    return response.json()["id"]


def _respond(client, request_id, action, receiver):
    response = client.post(
        f"/api/friends/requests/{request_id}/{action}",
        headers=receiver["headers"]
    )

    assert response.status_code == 200


def _friend_ids(client, user):
    response = client.get(FRIENDS_URL, headers=user["headers"])

    assert response.status_code == 200

    return sorted(friend["id"] for friend in response.json())


@pytest.fixture
def users(client):
    """ארבע משתמשות רשומות."""

    return {
        name: _register(client, full_name, name)
        for name, full_name in (
            ("maya", "מאיה לוי"),
            ("noa", "נועה כהן"),
            ("yael", "יעל ברק"),
            ("dana", "דנה לוי"),
        )
    }


def test_friends_from_both_directions(client, users):
    """קריטריון 1: חברה שאישרה את הבקשה שלי וחברה שאת בקשתה אישרתי."""

    maya, noa, yael = users["maya"], users["noa"], users["yael"]

    _respond(client, _send(client, maya, noa), "accept", noa)
    _respond(client, _send(client, yael, maya), "accept", maya)

    assert _friend_ids(client, maya) == sorted([noa["id"], yael["id"]])
    assert _friend_ids(client, noa) == [maya["id"]]
    assert _friend_ids(client, yael) == [maya["id"]]


def test_friend_details(client, users):
    """קריטריון 2: לכל חברה מוצגים הפרטים הזמינים במערכת."""

    maya, noa = users["maya"], users["noa"]

    _respond(client, _send(client, maya, noa), "accept", noa)

    friends = client.get(FRIENDS_URL, headers=maya["headers"]).json()

    assert len(friends) == 1
    assert friends[0]["id"] == noa["id"]
    assert friends[0]["full_name"] == "נועה כהן"
    assert friends[0]["username"] == "noa"
    assert friends[0]["email"] == "noa@example.com"
    assert friends[0]["friendship_id"]
    assert "friends_since" in friends[0]


def test_only_accepted_friendships_are_listed(client, users):
    """בקשות ממתינות ודחויות אינן חלק מרשימת החברים."""

    maya = users["maya"]

    _send(client, maya, users["noa"])
    _respond(client, _send(client, maya, users["yael"]), "reject", users["yael"])

    assert _friend_ids(client, maya) == []
    assert _friend_ids(client, users["noa"]) == []
    assert _friend_ids(client, users["yael"]) == []


def test_list_updates_when_friendships_change(client, users):
    """קריטריון 4: הרשימה מתעדכנת בהתאם לשינויים בקשרי החברות."""

    maya, noa, yael = users["maya"], users["noa"], users["yael"]

    first = _send(client, maya, noa)
    second = _send(client, yael, maya)

    assert _friend_ids(client, maya) == []

    _respond(client, first, "accept", noa)
    assert _friend_ids(client, maya) == [noa["id"]]

    _respond(client, second, "accept", maya)
    assert _friend_ids(client, maya) == sorted([noa["id"], yael["id"]])


def test_other_users_friendships_are_not_listed(client, users):
    """חברויות בין משתמשות אחרות אינן מופיעות ברשימה שלי."""

    noa, dana = users["noa"], users["dana"]

    _respond(client, _send(client, noa, dana), "accept", dana)

    assert _friend_ids(client, users["maya"]) == []


def test_friends_list_rejects_invalid_token(client):
    """דרישת אבטחה: רק משתמשת מחוברת רואה את רשימת החברים שלה."""

    response = client.get(
        FRIENDS_URL,
        headers={"Authorization": "Bearer not-a-real-token"}
    )

    assert response.status_code == 401
