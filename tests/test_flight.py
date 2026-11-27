"""Flight software tests. Run with:  python -m pytest -q"""
import json

import pytest

import conftest
from conftest import FAKE, FakeMQTT


@pytest.fixture
def sc(monkeypatch):
    FAKE.update({"adc": {26: 0.24, 28: 0.73, 4: 0.214}, "imu_present": True,
                 "gyro_dps": (0.0, 0.0, 0.0), "dht": (24.0, 40.0), "wifi": True})
    import mqtt_simple
    monkeypatch.setattr(mqtt_simple, "MQTTClient", FakeMQTT)
    import main
    monkeypatch.setattr(main, "MQTTClient", FakeMQTT)
    monkeypatch.setattr(main.config, "CALLSIGN", "halcon-1")
    FakeMQTT.instances.clear()
    return main.Spacecraft()


def tlm_packets(client):
    return [json.loads(m) for t, m in client.published if t.endswith("/tlm")]


def events(client):
    return [json.loads(m) for t, m in client.published if t.endswith("/evt")]


def test_callsign_and_topics(sc):
    assert sc.callsign == "HALCON-1"
    assert sc.t_tlm == "cdlab/v1/DM1/HALCON-1/tlm"


def test_unset_callsign_gets_placeholder(monkeypatch):
    import main
    assert main.clean_callsign("CHANGE-ME").startswith("UNNAMED-")


def test_nominal_all_green(sc):
    sc.run(max_steps=3)
    client = FakeMQTT.instances[-1]
    assert events(client)[0]["evt"] == "AOS"
    pkts = tlm_packets(client)
    assert len(pkts) == 3
    p = pkts[-1]
    assert 4.6 <= p["bat_v"] <= 5.6
    assert p["h_all"] == 0 and p["lit"] == 1 and p["rssi"] == -52


def test_low_battery_goes_red_then_auto_safe(sc):
    FAKE["adc"][28] = 0.60  # 0.60 * 3.3 * 2 = 3.96 V
    sc.run(max_steps=6)
    client = FakeMQTT.instances[-1]
    pkts = tlm_packets(client)
    assert pkts[0]["h_pwr"] == 2
    assert sc.mode == "SAFE"
    assert any(e["evt"] == "AUTO_SAFE" for e in events(client))


def test_unplugged_dht_reports_no_data(sc):
    FAKE["dht"] = None
    sc.run(max_steps=1)
    p = tlm_packets(FakeMQTT.instances[-1])[-1]
    assert p["air_c"] is None and p["h_thm"] == 3 and p["h_all"] == 3


def test_tumbling(sc):
    FAKE["gyro_dps"] = (40.0, 10.0, 0.0)
    sc.run(max_steps=1)
    p = tlm_packets(FakeMQTT.instances[-1])[-1]
    assert p["rate"] > 30 and p["h_adcs"] == 2


def test_eclipse(sc):
    FAKE["adc"][26] = 0.95
    sc.run(max_steps=1)
    p = tlm_packets(FakeMQTT.instances[-1])[-1]
    assert p["lit"] == 0 and p["h_all"] == 0  # eclipse is a state, not a fault


def test_commands(sc):
    sc.run(max_steps=1)
    client = FakeMQTT.instances[-1]
    for cmd in ("PING", "SAFE", "nominal", "FIRE"):
        client.inbox.append((sc.t_cmd, cmd))
        sc.poll_commands()
    evts = [(e["evt"], e.get("cmd")) for e in events(client)]
    assert ("ACK", "PING") in evts and ("ACK", "SAFE") in evts
    assert ("ACK", "NOMINAL") in evts and ("NAK", "FIRE") in evts
    assert sc.mode == "NOMINAL"


def test_no_wifi_keeps_flying_on_serial(sc, capsys):
    FAKE["wifi"] = False
    sc.run(max_steps=2)
    out = capsys.readouterr().out
    assert "no Wi-Fi" in out and "COM RED" in out


def test_public_broker_without_login(sc):
    sc.run(max_steps=1)
    c = FakeMQTT.instances[-1]
    assert c.server == "broker.hivemq.com" and c.port == 1883
    assert "ssl" not in c.kw and "user" not in c.kw


def test_private_broker_uses_tls_and_login(sc, monkeypatch):
    import main
    monkeypatch.setattr(main.config, "BROKER", "abc123.s1.eu.hivemq.cloud")
    monkeypatch.setattr(main.config, "PORT", 8883)
    monkeypatch.setattr(main.config, "MQTT_USER", "dm1-spacecraft")
    monkeypatch.setattr(main.config, "MQTT_PASS", "pw")
    monkeypatch.setattr(main.config, "TLS", True)
    sc.run(max_steps=2)
    c = FakeMQTT.instances[-1]
    assert c.server == "abc123.s1.eu.hivemq.cloud" and c.port == 8883
    assert c.kw["user"] == "dm1-spacecraft" and c.kw["password"] == "pw"
    assert c.kw["ssl"] is not None
    assert len(tlm_packets(c)) == 2
