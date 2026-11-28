# DM-1 Countdown Demo Mission

A 2-hour taste of Rank 1 (Countdown). Students fly a spacecraft in a simulator, build the same
spacecraft on a breadboard, and run a live health check from mission control.

**Mission question:** Can our spacecraft report its own health?

| Folder | What it is |
| --- | --- |
| `flight/` | Flight software (MicroPython). The same files run in Wokwi and on a Raspberry Pi Pico 2 W. `broker_login_example.py` is the template for your private broker login. |
| `wokwi/` | The simulator wiring (`diagram.json`) and how to publish the Wokwi project. |
| `docs/` | GitHub Pages site: **Mission Control** (`index.html`), **Orbit Sandbox** (`orbit.html`), student guides in English and Spanish. |
| `ground/grafana/` | Instructor console for Grafana Cloud (MQTT data source). |
| `tools/` | `fake_spacecraft.py` for rehearsals without hardware. |
| `tests/` | Flight software tests that run on a laptop with fake hardware. |

## How it fits together

```
 Wokwi simulator (SIL)  ─┐  MQTT over TLS              ┌─> Mission Control web page (projector; ground login)
                         ├─ (spacecraft login) ─> your ─┤
 Pico 2 W FlatSat (HIL) ─┘  telemetry up,   EMQX Cloud  └─> Grafana Cloud console (projector; ground login)
                            commands down   broker (free)
```

Two broker logins, both created in your EMQX Cloud console (free Serverless plan). HiveMQ Cloud brokers work too
(HiveMQ stopped creating free Serverless brokers in 2026 and retires them on 2026-12-31):

| Login | Used by | Where you type it |
| --- | --- | --- |
| `dm1-spacecraft` | Wokwi project and the Pico | `flight/broker_login.py` (copied from `broker_login_example.py`; never committed) |
| `dm1-ground` | Mission Control, Grafana, `fake_spacecraft.py` | The **Ground link** button on Mission Control; Grafana's data source; `DM1_USER`/`DM1_PASS` |

Without `broker_login.py` the spacecraft uses HiveMQ's public test broker, and Mission Control offers the same
under **Ground link → Use public test broker**. Use that only for a quick bench test.

Topics: `cdlab/v1/<MISSION>/<CALLSIGN>/tlm` (telemetry, JSON, 1 per second),
`.../evt` (events: AOS, ACK, NAK, AUTO_SAFE, LOS) and `.../cmd` (commands: PING, SAFE, NOMINAL, LED_TEST).

## Instructor quick start

1. **Publish Mission Control.** Fork or push this repo to GitHub, then Settings → Pages → Deploy from branch → `main`, folder `/docs`.
   Your page will be `https://<your-user>.github.io/countdown-demo/`. Test it with `?demo=1` on the end.
2. **Create the private broker.** Sign up at [EMQX Cloud](https://www.emqx.com/en/cloud) and create a **Serverless**
   deployment, keeping the monthly spend limit at **0** (free: 1 million session minutes and 1 GB a month, no card).
   Under **Access Control → Authentication**, add two users, `dm1-ground` and `dm1-spacecraft`. Copy the
   **Address** from the deployment's Overview page (ports 8883 for MQTT over TLS, 8084 for secure WebSocket). Open Mission Control → **Ground link**
   and sign in with `dm1-ground`.
3. **Publish the Wokwi project.** Follow `wokwi/README.md`. Share the link with students; they do not need an account.
4. **Set up Grafana Cloud.** Follow `ground/grafana/README.md`.
5. **Flash the FlatSat.** Install MicroPython for the Pico 2 W
   ([micropython.org/download/RPI_PICO2_W](https://micropython.org/download/RPI_PICO2_W/)). Copy
   `flight/broker_login_example.py` to `flight/broker_login.py` and fill in the broker address and the
   `dm1-spacecraft` password. Edit `WIFI_NETWORKS` in `config.py` to include your 2.4 GHz hotspot. Then copy the
   six files `config.py`, `health.py`, `sensors.py`, `mqtt_simple.py`, `main.py` and `broker_login.py` to the board
   with Thonny or `mpremote cp ...`. (`broker_login_example.py` does not need to go on the board.)
6. **Rehearse.** `pip install paho-mqtt`, set `DM1_BROKER` and `DM1_USER=dm1-ground`, then
   `python tools/fake_spacecraft.py --callsign TEST-1 --fault battery` and watch it on Mission Control and Grafana.

## FlatSat wiring (Pico 2 W)

| Part | Part pin | Pico pin | Physical pin | Wire color |
| --- | --- | --- | --- | --- |
| Power rail + | — | 3V3(OUT) | 36 | red |
| Ground rail − | — | GND | 38 | black |
| MPU6050 IMU | VCC / GND | + / − rail | — | red / black |
| MPU6050 IMU | SDA | GP4 | 6 | blue |
| MPU6050 IMU | SCL | GP5 | 7 | yellow |
| DHT22 thermal | + / − | + / − rail | — | red / black |
| DHT22 thermal | OUT (data) | GP15 | 20 | green |
| Light sensor (sun) | VCC / GND | + / − rail | — | red / black |
| Light sensor (sun) | AO | GP26 | 31 | orange |
| Battery knob (10 kΩ pot) | outer legs | + / − rail | — | red / black |
| Battery knob (10 kΩ pot) | middle leg | GP28 | 34 | purple |
| Green LED + 220 Ω | long leg via resistor | GP14 | 19 | green |
| Red LED + 220 Ω | long leg via resistor | GP13 | 17 | orange |
| Both LEDs | short leg | − rail | — | black |

**Power:** a USB wall adapter (5 V) into the Pico's micro-USB port. The battery knob stands in for a
battery, so the POWER subsystem and its fault drill work without any cells. No soldering: buy every part
with its pins already attached.

## Health limits (spacecraft judges itself)

| Subsystem | Measure | GREEN | YELLOW | RED |
| --- | --- | --- | --- | --- |
| POWER | battery volts | 4.6 – 5.6 | 4.3 – 4.6 or 5.6 – 6.0 | < 4.3 or > 6.0 |
| THERMAL | air °C | 0 – 40 | −10 – 0 or 40 – 50 | < −10 or > 50 |
| ADCS | rotation °/s | < 10 | 10 – 30 | > 30 (tumbling) |
| COMMS | signal dBm | > −70 | −85 – −70 | < −85, or no ground link |

A sensor that does not answer reports NO DATA. Five POWER-red packets in a row put the spacecraft in SAFE mode
until mission control sends NOMINAL.

## Tests

```
pip install pytest
python -m pytest -q
```

## Privacy and security

- The broker is private and the links are encrypted (TLS). Telemetry still carries only sensor numbers and a
  made-up callsign. Never put a student's name in a callsign.
- Students need no accounts: Wokwi runs without sign-in, and they watch Mission Control on the projector
  (or the shared screen on a video call).
- The spacecraft login sits in `broker_login.py` inside your shared Wokwi project, so anyone with that link can
  read it. That is why it is a separate login from `dm1-ground`. Change its password in the broker console after
  each session and update `broker_login.py`.
- The ground login is typed into Mission Control and kept only in that browser (for the tab session, or on the
  computer if you tick **Remember**). It is never in the repo or the web page.
- The Pico encrypts its link but does not check the broker's certificate (no certificate store on board).
  `fake_spacecraft.py` and Grafana do check it.

## License

Copyright (c) 2026 Jesus Charles. All rights reserved. This is proprietary software: you may use it only
under a written partner agreement. See [LICENSE](LICENSE).

Third-party code keeps its own license: `flight/mqtt_simple.py` is umqtt.simple from micropython-lib (MIT),
and Mission Control includes MQTT.js (MIT). See [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).
