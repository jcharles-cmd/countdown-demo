#!/usr/bin/env python3
"""Rehearsal spacecraft: publishes DM-1 telemetry from a laptop, no hardware or Wokwi needed.

Use it to check Mission Control and Grafana before a session.

    pip install paho-mqtt
    python tools/fake_spacecraft.py --callsign TEST-1
    python tools/fake_spacecraft.py --callsign TEST-2 --fault battery   # drains the battery after 30 s

Faults: battery (POWER goes red, auto-safe), tumble (ADCS red for 15 s), thermal (THERMAL NO DATA).
Commands from Mission Control (PING, SAFE, NOMINAL, LED_TEST) are acknowledged.
"""
import argparse
import json
import math
import random
import sys
import time

try:
    import paho.mqtt.client as mqtt
except ImportError:
    sys.exit("Install the MQTT library first:  pip install paho-mqtt")

LIMITS = {"bat_v": (4.3, 4.6, 5.6, 6.0), "air_c": (-10, 0, 40, 50), "rate": (-1, -1, 10, 30), "rssi": (-85, -70, 0, 10)}


def check(name, v):
    if v is None:
        return 3
    a, b, c, d = LIMITS[name]
    return 2 if v < a or v > d else 1 if v < b or v > c else 0


def worst(*codes):
    rank = {0: 0, 1: 1, 3: 2, 2: 3}
    return max(codes, key=lambda c: rank[c])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--callsign", default="TEST-1")
    ap.add_argument("--mission", default="DM1")
    ap.add_argument("--broker", default="broker.hivemq.com")
    ap.add_argument("--port", type=int, default=1883)
    ap.add_argument("--fault", choices=["none", "battery", "tumble", "thermal"], default="none")
    a = ap.parse_args()

    root = f"cdlab/v1/{a.mission}/{a.callsign.upper()}"
    state = {"mode": "NOMINAL", "red": 0, "bat": 4.85}

    def evt(name, **kw):
        msg = {"sc": a.callsign.upper(), "evt": name, "met": round(time.time() - t0, 1), "mode": state["mode"], **kw}
        c.publish(root + "/evt", json.dumps(msg))

    def on_message(client, userdata, m):
        cmd = m.payload.decode().strip().upper()
        print("CMD  :", cmd)
        if cmd in ("PING", "LED_TEST"):
            evt("ACK", cmd=cmd)
        elif cmd == "SAFE":
            state["mode"] = "SAFE"
            evt("ACK", cmd=cmd)
        elif cmd == "NOMINAL":
            state["mode"], state["red"] = "NOMINAL", 0
            evt("ACK", cmd=cmd)
        else:
            evt("NAK", cmd=cmd, why="unknown command")

    c = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id=f"{a.callsign}-{random.getrandbits(24):06x}")
    c.will_set(root + "/evt", json.dumps({"sc": a.callsign.upper(), "evt": "LOS"}))
    c.on_message = on_message
    c.connect(a.broker, a.port, keepalive=30)
    c.subscribe(root + "/cmd")
    c.loop_start()
    t0 = time.time()
    evt("AOS", fsw="fake_spacecraft")
    print(f"Publishing to {root}/tlm  (Ctrl+C to stop)")
    seq = 0
    try:
        while True:
            s = time.time() - t0
            seq += 1
            if a.fault == "battery" and s > 30:
                state["bat"] = max(3.9, state["bat"] - 0.03)
            t = {"sc": a.callsign.upper(), "seq": seq, "met": round(s, 1), "mode": state["mode"],
                 "bat_v": round(state["bat"] + random.uniform(-0.01, 0.01), 2),
                 "air_c": None if a.fault == "thermal" and s > 20 else round(24 + math.sin(s / 40), 1),
                 "rh": 40.0,
                 "rate": round(35 + random.random() * 5, 1) if a.fault == "tumble" and 20 < s < 35 else round(random.random() * 0.6, 1),
                 "sun": round(50 + 45 * math.sin(s / 20)), "rssi": -55 + random.randint(-3, 3),
                 "cpu_c": 30.0, "mem": 150000}
            t["lit"] = 1 if t["sun"] >= 40 else 0
            t["h_pwr"], t["h_thm"] = check("bat_v", t["bat_v"]), check("air_c", t["air_c"])
            t["h_adcs"], t["h_com"] = check("rate", t["rate"]), check("rssi", t["rssi"])
            t["h_all"] = worst(t["h_pwr"], t["h_thm"], t["h_adcs"], t["h_com"])
            state["red"] = state["red"] + 1 if t["h_pwr"] == 2 else 0
            if state["mode"] == "NOMINAL" and state["red"] >= 5:
                state["mode"] = t["mode"] = "SAFE"
                evt("AUTO_SAFE", why="POWER red", bat_v=t["bat_v"])
            c.publish(root + "/tlm", json.dumps(t))
            print(f"#{seq} {t['mode']} bat {t['bat_v']} V  air {t['air_c']} C  rate {t['rate']}  all {['GREEN','YELLOW','RED','NO DATA'][t['h_all']]}")
            time.sleep(5 if state["mode"] == "SAFE" else 1)
    except KeyboardInterrupt:
        evt("LOS")
        c.loop_stop()


if __name__ == "__main__":
    main()
