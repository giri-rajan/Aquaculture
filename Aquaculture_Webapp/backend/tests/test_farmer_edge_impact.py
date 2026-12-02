"""First alert, impact figures, farmer brief and the voice socket, all without a model: no key is set in tests."""
import asyncio
import time

import pytest
from aquasentinel import main
from aquasentinel.agents import edge
from fastapi.testclient import TestClient


@pytest.fixture(scope="module")
def client():
    with TestClient(main.app) as c:
        yield c


def _anomaly(hub, zone="SW"):
    return hub.store.insert("anomalies", started=time.time(), zone=zone, lat=11.0, lon=77.0, params=["ph", "ec"],
                            peak={"ph": 9.4, "ec": 1900}, baseline={"ph": 7.6, "ec": 420}, status="open")


def test_first_alert_falls_back_to_the_rule(client):
    hub = main.hub
    aid = _anomaly(hub)
    asyncio.run(hub._first_alert(aid))
    alert = hub.store.get("anomalies", aid)["edge_alert"]
    assert alert["by"] == "rule" and alert["model"] is None and alert["seconds"] >= 0
    assert "SW" in alert["title"] and "pH" in alert["body"]
    assert [c["direction"] for c in alert["facts"]["changes"]] == ["up", "up"]


def test_gemma_reply_parsing():
    assert edge._parse("**TITLE:** Water change\nBODY: One. Two.") == ("Water change", "One. Two.")
    assert edge._parse("Water change\nOne.\nTwo.") == ("Water change", "One. Two.")
    with pytest.raises(ValueError):
        edge._parse("only one line")


def test_impact_reports_measured_times_only(client):
    hub = main.hub
    aid = _anomaly(hub)
    asyncio.run(hub._first_alert(aid))
    d = client.get("/api/impact").json()
    assert {"readings", "readings_per_hour", "speed_scale", "events", "median"} <= d.keys()
    ev = next(e for e in d["events"] if e["anomaly_id"] == aid)
    assert ev["first_alert_by"] == "rule" and ev["first_alert_s"] is not None
    assert ev["source_s"] is None and ev["diagnosis_s"] is None          # not traced, not diagnosed: nothing is made up


def test_farmer_brief_without_gemini(client):
    r = client.get("/api/farmer", params={"zone": "SW", "lang": "ta"})
    assert r.status_code == 200 and r.json()["brief"] is None and r.json()["language"] == "ta"
    assert client.get("/api/farmer", params={"zone": "Atlantis"}).status_code == 404
    facts = main.hub.farmer_facts("SW")
    assert facts["zone"] == "SW" and facts["data_is_simulated"] is True


def test_telugu_and_kannada_are_supported_everywhere(client):
    from aquasentinel import config
    from aquasentinel.agents import service, voice
    before = main.hub.language
    try:
        for lang in ("te", "kn"):
            assert client.post("/api/settings", json={"language": lang}).json() == {"language": lang}
            assert client.get("/api/farmer", params={"zone": "SW", "lang": lang}).json()["language"] == lang
        assert client.post("/api/settings", json={"language": "xx"}).status_code == 422
    finally:
        main.hub.language = before
    # Every language the API accepts has a name for each model, and each alert is written in all of them
    for names in (service.LANGUAGES, edge.LANGUAGE_NAMES, voice.LANGUAGE_NAMES):
        assert set(names) == set(config.LANGUAGE_CODES)
    assert {"english", "tamil", "hindi", "telugu", "kannada"} == set(service.Alerts.model_fields)


def test_voice_socket_says_when_not_configured(client):
    with client.websocket_connect("/ws/voice") as ws:
        msg = ws.receive_json()
    assert msg["type"] == "error" and "GEMINI_LIVE_MODEL" in msg["message"]


def test_edge_alert_column_survives_reset(client):
    hub = main.hub
    asyncio.run(hub.reset())
    aid = _anomaly(hub)
    hub.store.update("anomalies", aid, edge_alert={"by": "rule", "title": "t"})
    assert hub.store.get("anomalies", aid)["edge_alert"]["by"] == "rule"


def test_reset_drops_a_first_alert_written_for_the_old_run(client, monkeypatch):
    """SQLite reuses ids after a reset: an alert still being written must not land on the new anomaly with the same id."""
    hub = main.hub
    aid = _anomaly(hub)

    async def slow_alert(row, zone, language):
        hub.generation += 1                         # what hub.reset() does while the model is still writing
        return edge.rule_alert(row, zone)

    monkeypatch.setattr(edge, "quick_alert", slow_alert)
    asyncio.run(hub._first_alert(aid))
    assert hub.store.get("anomalies", aid).get("edge_alert") is None


def test_farmer_facts_add_the_oxygen_the_model_cannot_see(client):
    hub = main.hub
    now = time.time()
    for i in range(5):
        hub.store.add_reading({"ts": now - i, "lat": 11.0, "lon": 77.0, "zone": "NE", "ph": 7.5, "do": 2.4, "temp": 29,
                               "ec": 400, "nitrate": 3, "turbidity": 10, "source": "test"})
    m = hub.farmer_facts("NE")["boat_measured"]
    assert m["oxygen"] == "very_low" and m["oxygen_mg_l"] == 2.4 and m["readings"] >= 5
    assert client.get("/api/farmer", params={"zone": "NE"}).json()["measured"]["oxygen"] == "very_low"


def test_an_overloaded_gemma_falls_back_to_the_rule_at_once(client, monkeypatch):
    """A 503 from Gemma gets one quick retry, not a 100 s wait: then the rule writes the alert."""
    from aquasentinel import config

    calls = []

    class Models:
        async def generate_content(self, **kw):
            calls.append(kw)
            raise RuntimeError("503 UNAVAILABLE. high demand")

    class Client:
        class aio:
            models = Models()

    monkeypatch.setattr(config, "GEMMA_READY", True)
    monkeypatch.setattr(edge, "_client", Client())
    hub = main.hub
    aid = _anomaly(hub)
    t0 = time.time()
    asyncio.run(hub._first_alert(aid))
    alert = hub.store.get("anomalies", aid)["edge_alert"]
    # every hedged request gets one quick retry, then the rule writes the alert
    assert alert["by"] == "rule" and len(calls) == 2 * edge.HEDGE and time.time() - t0 < 4


def test_hedged_gemma_uses_the_first_good_answer(client, monkeypatch):
    """Three requests go out at once; a slow one must not hold up the alert once a fast one has answered."""
    from aquasentinel import config

    class Reply:
        text = "TITLE: Water change in SW\nBODY: pH rose in zone SW. Keep aerators ready; the boat is tracing the source."

    n = {"i": 0}

    class Models:
        async def generate_content(self, **kw):
            n["i"] += 1
            await asyncio.sleep(0.1 if n["i"] == 2 else 30)        # only the second request is fast
            return Reply()

    class Client:
        class aio:
            models = Models()

    monkeypatch.setattr(config, "GEMMA_READY", True)
    monkeypatch.setattr(edge, "_client", Client())
    aid = _anomaly(main.hub)
    t0 = time.time()
    asyncio.run(main.hub._first_alert(aid))
    alert = main.hub.store.get("anomalies", aid)["edge_alert"]
    assert alert["by"] == "gemma" and alert["title"] == "Water change in SW" and time.time() - t0 < 2
