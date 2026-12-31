"""בדיקות למיקום האירוע (US 119) ולקישור Waze ידני (US 120)."""

import pytest

from tests.test_events import _create_event, _register


WAZE = "https://waze.com/ul?ll=32.1,34.8&navigate=yes"


@pytest.fixture
def guest_headers(client):
    """כותרת ההרשאה של משתמשת שאינה המארגנת."""

    return _register(client, "יעל ברק", "yael@example.com")


def _create(client, headers, **overrides):
    """יוצרת אירוע ומחזירה את הפרטים שלו."""

    response = _create_event(client, headers, **overrides)
    assert response.status_code == 201

    return response.json()


def _edit(client, headers, event_id, **changes):
    return client.patch(
        f"/api/events/{event_id}", json=changes, headers=headers
    )


def _get(client, headers, event_id):
    return client.get(f"/api/events/{event_id}", headers=headers)


def _join(client, organizer, guest, event_id):
    """מזמינה את האורחת ומאשרת בשמה את ההזמנה."""

    client.post(
        f"/api/events/{event_id}/invitations",
        json={"email": "yael@example.com"},
        headers=organizer
    )
    response = client.post(f"/api/events/{event_id}/accept", headers=guest)
    assert response.status_code == 200


# ---------------------------------------------------------------------------
# US 119 – מיקום
# ---------------------------------------------------------------------------

def test_us119_ac2_ac7_ac8_location_is_saved_and_updated(client, auth_headers):
    """קריטריונים 2, 7 ו-8: המיקום נשמר, מתעדכן ומוצג בפרטי האירוע."""

    event = _create(client, auth_headers, location="  פארק הירקון ")
    assert event["location"] == "פארק הירקון"

    _edit(client, auth_headers, event["id"], location="חוף גורדון")

    saved = _get(client, auth_headers, event["id"]).json()
    assert saved["location"] == "חוף גורדון"


def test_us119_ac3_ac4_event_is_saved_with_undecided_location(
    client, auth_headers
):
    """קריטריונים 3 ו-4: אפשר לשמור אירוע שהמיקום שלו טרם נקבע."""

    event = _create(client, auth_headers, location_tbd=True)

    assert event["location_tbd"] is True
    assert event["location"] is None


def test_us119_ac7_marking_undecided_clears_the_old_location(
    client, auth_headers
):
    """קריטריון 7: סימון "טרם נקבע" מוחק את המיקום הקודם."""

    event = _create(client, auth_headers, location="פארק הירקון")
    _edit(client, auth_headers, event["id"], location_tbd=True)

    saved = _get(client, auth_headers, event["id"]).json()
    assert saved["location_tbd"] is True
    assert saved["location"] is None


def test_us119_ac7_location_can_be_removed(client, auth_headers):
    """קריטריון 7: null שנשלח במפורש מוחק את המיקום."""

    event = _create(client, auth_headers, location="פארק הירקון")
    response = _edit(client, auth_headers, event["id"], location=None)

    assert response.status_code == 200
    assert _get(client, auth_headers, event["id"]).json()["location"] is None


def test_us119_ac7_other_edits_keep_location_and_link(client, auth_headers):
    """שדה שלא נשלח לא משתנה: עריכת השם לא מוחקת מיקום וקישור."""

    event = _create(
        client, auth_headers, location="פארק הירקון", waze_url=WAZE
    )
    _edit(client, auth_headers, event["id"], name="שם חדש")

    saved = _get(client, auth_headers, event["id"]).json()
    assert saved["name"] == "שם חדש"
    assert saved["location"] == "פארק הירקון"
    assert saved["waze_url"] == WAZE


def test_us119_ac7_cannot_change_location_of_cancelled_event(
    client, auth_headers
):
    """קריטריון 7: העדכון אפשרי רק כל עוד האירוע פעיל."""

    event = _create(client, auth_headers, location="פארק הירקון")
    client.post(f"/api/events/{event['id']}/cancel", headers=auth_headers)

    response = _edit(client, auth_headers, event["id"], location="אחר")
    assert response.status_code == 409


# ---------------------------------------------------------------------------
# US 120 – קישור Waze
# ---------------------------------------------------------------------------

def test_us120_ac2_ac3_ac5_link_without_location(
    client, auth_headers, guest_headers
):
    """קריטריונים 2, 3 ו-5: קישור בלי מיקום, זמין גם למשתתפת."""

    event = _create(client, auth_headers, location_tbd=True, waze_url=WAZE)
    _join(client, auth_headers, guest_headers, event["id"])

    seen = _get(client, guest_headers, event["id"]).json()
    assert seen["waze_url"] == WAZE
    assert seen["location_tbd"] is True


def test_us120_ac5_link_is_hidden_without_access(
    client, auth_headers, guest_headers
):
    """קריטריון 5: מי שאין לה גישה לאירוע לא רואה את הקישור."""

    event = _create(client, auth_headers, waze_url=WAZE)

    assert _get(client, guest_headers, event["id"]).status_code == 404


def test_us120_ac6_link_can_be_updated(client, auth_headers):
    """קריטריון 6: המארגנת מעדכנת את הקישור."""

    event = _create(client, auth_headers, waze_url=WAZE)
    changed = "https://ul.waze.com/ul?q=home"
    _edit(client, auth_headers, event["id"], waze_url=changed)

    saved = _get(client, auth_headers, event["id"]).json()
    assert saved["waze_url"] == changed


@pytest.mark.parametrize("empty", [None, "", "   "])
def test_us120_ac6_link_can_be_removed(client, auth_headers, empty):
    """קריטריון 6: שדה שנשלח ריק מוחק את הקישור."""

    event = _create(client, auth_headers, waze_url=WAZE)
    response = _edit(client, auth_headers, event["id"], waze_url=empty)

    assert response.status_code == 200
    assert _get(client, auth_headers, event["id"]).json()["waze_url"] is None


def test_us120_ac6_only_organizer_can_change_the_link(
    client, auth_headers, guest_headers
):
    """הרשאות: משתתפת לא יכולה לשנות את הקישור, ובלי טוקן מוחזר 401."""

    event = _create(client, auth_headers, waze_url=WAZE)
    _join(client, auth_headers, guest_headers, event["id"])

    assert _edit(
        client, guest_headers, event["id"], waze_url=None
    ).status_code == 403
    assert _edit(client, {}, event["id"], waze_url=None).status_code == 401


@pytest.mark.parametrize("url", [
    "javascript:alert(1)",
    "http://waze.com/ul",
    "https://evil.com/waze.com",
    "https://waze.com.evil.com/ul",
    "https://notwaze.com/ul",
    # הדפדפן קורא \ כמו /, ולכן שני אלה היו נפתחים ב-evil.com
    "https://evil.com\\.waze.com",
    "https://evil.com\\@waze.com/ul",
    "https://waze.com@evil.com/ul",
    "waze"
])
def test_us120_ac7_only_waze_links_are_accepted(client, auth_headers, url):
    """קריטריון 7: משתתפות לוחצות על הקישור, ולכן מותרת רק כתובת של Waze."""

    assert _create_event(
        client, auth_headers, waze_url=url
    ).status_code == 422

    event = _create(client, auth_headers)
    assert _edit(
        client, auth_headers, event["id"], waze_url=url
    ).status_code == 422
