"""Flight software tests. Run with:  python -m pytest -q"""
import json

import pytest

import conftest
from conftest import FAKE, FakeMQTT


@pytest.fixture
def sc(monkeypatch):
    FAKE.update({"adc": {26: 0.24, 27: 0.5, 28: 0.73, 4: 0.214}, "pins": {}, "imu_present": True,
                 "gyro_dps": (0.0, 0.0, 0.0), "dht": (24.0, 40.0), "wifi": True, "wifi_after": 0, "rssi": -52})
    conftest.WLAN.connects = 0
    import mqtt_simple
    monkeypatch.setattr(mqtt_simple, "MQTTClient", FakeMQTT)
    import main
    monkeypatch.setattr(main, "MQTTClient", FakeMQTT)
    monkeypatch.setattr(main.config, "CALLSIGN", "halcon-1")
    monkeypatch.setattr(main.config, "DEPLOY_WAIT_S", 0)
    monkeypatch.setattr(main.config, "RADIO_WAIT_S", 0)
    FakeMQTT.instances.clear()
    conftest.PWM.log.clear()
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


def test_slow_wifi_join_keeps_waiting(sc, capsys):
    FAKE["wifi_after"] = 4  # Wokwi-GUEST takes a few loops to join
    sc.run(max_steps=8)
    assert conftest.WLAN.connects == 1  # no restart while joining
    assert "Wi-Fi up on Wokwi-GUEST" in capsys.readouterr().out
    assert tlm_packets(FakeMQTT.instances[-1])


def test_no_rssi_reading_keeps_com_green(sc, capsys):
    FAKE["rssi"] = -2147483648  # the Wokwi radio can't report signal strength
    sc.run(max_steps=3)
    pkts = tlm_packets(FakeMQTT.instances[-1])
    assert pkts[-1]["rssi"] is None and pkts[-1]["h_com"] == 0 and pkts[-1]["h_all"] == 0
    assert capsys.readouterr().out.count("no signal-strength reading") == 1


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


# ---- full-kit additions: separation, antenna deploy, radio silence, heater, beacon ----

def test_separation_then_deploy_then_aos_with_playback(sc):
    sc.run(max_steps=2)
    client = FakeMQTT.instances[-1]
    evts = [e["evt"] for e in events(client)]
    assert evts[:3] == ["AOS", "SEPARATION", "ANTENNA_DEPLOYED"]
    assert events(client)[1].get("stored") == 1  # recorded during radio silence, sent at AOS
    p = tlm_packets(client)[-1]
    assert p["ant"] == 1 and sc.deployed


def test_radio_stays_silent_during_wait(sc, monkeypatch, capsys):
    import main
    monkeypatch.setattr(main.config, "RADIO_WAIT_S", 999)
    sc.run(max_steps=2)
    assert not FakeMQTT.instances  # never tried to connect
    out = capsys.readouterr().out
    assert "SEPARATION" in out and "COM SILENT" in out
    assert sc.last_tlm["h_com"] == 0 and sc.last_tlm["h_all"] == 0
    assert [e["evt"] for e in sc.backlog][0] == "SEPARATION"


def test_antenna_waits_for_deploy_time(sc, monkeypatch):
    import main
    monkeypatch.setattr(main.config, "DEPLOY_WAIT_S", 999)
    sc.run(max_steps=1)
    assert not sc.deployed and tlm_packets(FakeMQTT.instances[-1])[-1]["ant"] == 0


def test_tag_in_holds_in_dispenser():
    FAKE["pins"] = {16: 1}
    import main
    s = main.Spacecraft()
    assert s.sep.tag_in()
    FAKE["pins"] = {16: 0}
    assert not s.sep.tag_in()


def test_heater_on_when_cold_off_when_warm(sc):
    FAKE["adc"][27] = 0.5  # 25 C, below the 26 C set point
    sc.run(max_steps=1)
    client = FakeMQTT.instances[-1]
    assert tlm_packets(client)[-1]["heater"] == 1
    FAKE["adc"][27] = 0.4  # about 34 C (warm finger)
    sc.step()
    p = tlm_packets(client)[-1]
    assert p["heater"] == 0 and 33 < p["bat_c"] < 36
    assert [e["evt"] for e in events(client) if e["evt"].startswith("HEATER")] == ["HEATER_ON", "HEATER_OFF"]


def test_unplugged_thermistor_leaves_heater_off(sc):
    FAKE["adc"][27] = 0.999
    sc.run(max_steps=1)
    p = tlm_packets(FakeMQTT.instances[-1])[-1]
    assert p["bat_c"] is None and p["heater"] == 0 and p["h_all"] == 0


def test_beacon_chirps_at_aos_and_twice_on_safe(sc):
    FAKE["adc"][28] = 0.60
    sc.run(max_steps=6)
    tones = [d for n, d in conftest.PWM.log if n == 18 and d > 0]
    assert len(tones) == 3  # one at AOS, two on AUTO_SAFE


def test_ping_beeps_once_long(sc):
    sc.run(max_steps=1)
    client = FakeMQTT.instances[-1]
    conftest.PWM.log.clear()
    client.inbox.append((sc.t_cmd, "PING"))
    sc.poll_commands()
    tones = [d for n, d in conftest.PWM.log if n == 18 and d > 0]
    assert len(tones) == 1
    assert ("ACK", "PING") in [(e["evt"], e.get("cmd")) for e in events(client)]
