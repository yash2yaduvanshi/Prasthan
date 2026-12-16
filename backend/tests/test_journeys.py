import datetime as dt

import pytest

from app import alerts, journeys
from app.db import Journey, Session, now
from app.places import locate
from app.security import unseal

CHECK_IN = "/api/journeys/traveller/check-ins"


def family(client, headers):
    return client.get("/api/journeys/family", headers=headers).json()


def kinds(client, headers):
    return [a["kind"] for a in family(client, headers)["alerts"]]


def row(headers):
    db = Session()
    return db, journeys.find(db, headers["X-Journey-Token"], "family")


def test_help_pin_alerts_family_but_looks_normal_to_anyone_watching(client, trip):
    traveller, home = trip
    body = {"lat": 13.75, "lon": 100.5, "note": "all good"}
    normal = client.post(CHECK_IN, headers=traveller, json={"pin": "2468", **body})
    asked = client.post(CHECK_IN, headers=traveller, json={"pin": "9753", **body})
    assert normal.status_code == asked.status_code == 200
    moving = {"next_due_at", "last_check_in_at"}
    strip = lambda r: {k: v for k, v in r.json().items() if k not in moving}  # noqa: E731
    assert strip(normal) == strip(asked)
    assert "help" not in asked.text.lower() and "help" not in client.get("/api/journeys/traveller", headers=traveller).text.lower()
    assert kinds(client, home) == ["help"]


def test_ending_with_the_help_pin_keeps_the_alarm(client, trip):
    traveller, home = trip
    assert client.post(CHECK_IN, headers=traveller, json={"pin": "9753", "end": True}).json()["ended"] is True
    view = family(client, home)
    assert view["alerts"][0]["kind"] == "help" and view["events"][-1]["kind"] == "help"


def test_missed_check_in(client, trip):
    _, home = trip
    assert kinds(client, home) == []
    db, journey = row(home)
    journey.next_due_at = now() - dt.timedelta(hours=2)
    db.commit()
    db.close()
    assert kinds(client, home) == ["missed"]


def test_leaving_the_planned_country(client, trip):
    traveller, home = trip
    client.post(CHECK_IN, headers=traveller, json={"pin": "2468", "lat": 11.56, "lon": 104.92})  # Phnom Penh
    assert kinds(client, home) == ["off_route"]
    assert family(client, home)["contacts"]["missions"][0]["country"] == "Cambodia"


def test_near_a_border_shows_both_embassies_and_does_not_guess_the_side(client, trip):
    traveller, home = trip
    client.post(CHECK_IN, headers=traveller, json={"pin": "2468", "lat": 16.695, "lon": 98.515})
    assert kinds(client, home) == ["risk_place"]
    assert {"Thailand", "Myanmar"} <= {m["country"] for m in family(client, home)["contacts"]["missions"]}


def test_wrong_pins_lock_and_warn(client, trip):
    traveller, home = trip
    codes = [client.post(CHECK_IN, headers=traveller, json={"pin": "0000"}).status_code for _ in range(5)]
    assert codes == [401, 401, 401, 401, 423]
    assert client.post(CHECK_IN, headers=traveller, json={"pin": "2468"}).status_code == 423
    assert kinds(client, home) == ["wrong_pin"]


def test_each_link_opens_only_its_own_page(client, trip):
    traveller, home = trip
    assert client.get("/api/journeys/family", headers=traveller).status_code == 404
    assert client.get("/api/journeys/traveller", headers=home).status_code == 404
    assert client.post("/api/journeys/family/delete", headers=traveller, json={"confirm": "delete"}).status_code == 404


def test_family_can_delete_everything(client, trip):
    _, home = trip
    assert client.post("/api/journeys/family/delete", headers=home, json={"confirm": "delete"}).status_code == 204
    assert client.get("/api/journeys/family", headers=home).status_code == 404


def test_names_pins_and_links_are_not_readable_in_the_database(client, trip):
    traveller, home = trip
    db, journey = row(home)
    stored = " ".join(str(getattr(journey, c.name)) for c in Journey.__table__.columns)
    db.close()
    for secret in ("Ravi", "Bangkok", "sunita@example.com", traveller["X-Journey-Token"], home["X-Journey-Token"]):
        assert secret not in stored
    assert "2468" not in (journey.pin_hash, journey.help_pin_hash) and journey.pin_hash.count(":") == 1
    assert unseal(journey.details)["traveller_name"] == "Ravi"


def test_old_journeys_are_deleted(client, trip):
    _, home = trip
    db, journey = row(home)
    journey.delete_after = now() - dt.timedelta(days=1)
    db.commit()
    assert journeys.purge_expired(db) >= 1
    db.close()
    assert client.get("/api/journeys/family", headers=home).status_code == 404


def test_alert_email_is_sent_once_and_again_after_it_clears(client, trip, monkeypatch):
    traveller, home = trip
    sent = []
    object.__setattr__(alerts.settings, "smtp_host", "mail.test")
    monkeypatch.setattr(alerts, "send", sent.append)
    try:
        client.post(CHECK_IN, headers=traveller, json={"pin": "9753"})
        mine = lambda: [m for m in sent if home["X-Journey-Token"] in m.get_content()]  # noqa: E731
        alerts.run_once()
        alerts.run_once()
        assert len(mine()) == 1
        assert mine()[0]["Subject"] == "URGENT: Ravi has asked for help" and mine()[0]["To"] == "sunita@example.com"
    finally:
        object.__setattr__(alerts.settings, "smtp_host", "")


@pytest.mark.parametrize("change", [{"help_pin": "2468"}, {"pin": "12"}, {"interval_minutes": 5}, {"legs": []},
                                    {"legs": [{"place": "Nowhere", "country": "Atlantis"}]}])
def test_bad_journeys_are_refused(client, change):
    body = {"traveller_name": "Ravi", "family_name": "Sunita", "pin": "2468", "help_pin": "9753", "interval_minutes": 360,
            "legs": [{"place": "Bangkok", "country": "Thailand"}]}
    assert client.post("/api/journeys", json=body | change).status_code == 422


def test_locations():
    assert locate(13.75, 100.5).country == "Thailand" and locate(13.75, 100.5).risk is None
    assert locate(13.656, 102.563).risk == "Poipet"
    assert len(locate(16.695, 98.515).borders) == 2


def test_security_headers_and_limits(client):
    reply = client.get("/api/health")
    assert reply.json() == {"status": "ok"}
    assert reply.headers["cache-control"] == "no-store" and "frame-ancestors 'none'" in reply.headers["content-security-policy"]
    assert client.post("/api/offers/read", content=b"", headers={"content-length": str(50 * 1024 * 1024)}).status_code == 413
