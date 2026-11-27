# DM-1 Countdown Demo Mission

A 2-hour taste of Rank 1 (Countdown). Students fly a spacecraft in a simulator, build the same
spacecraft on a breadboard, and run a live health check from mission control.

**Mission question:** Can our spacecraft report its own health?

| Folder | What it is |
| --- | --- |
| `flight/` | Flight software (MicroPython). The same files run in Wokwi and on a Raspberry Pi Pico 2 W. |
| `wokwi/` | The simulator wiring (`diagram.json`) and how to publish the Wokwi project. |
| `docs/` | GitHub Pages site: **Mission Control** (`index.html`), **Orbit Sandbox** (`orbit.html`), student guides in English and Spanish. |
| `ground/grafana/` | Instructor console for Grafana Cloud (MQTT data source). |
| `tools/` | `fake_spacecraft.py` for rehearsals without hardware. |
| `tests/` | Flight software tests that run on a laptop with fake hardware. |

## How it fits together

```
 Wokwi simulator (SIL)  ─┐                                   ┌─> Mission Control web page (students, parents, phones)
                         ├─ MQTT ─> broker.hivemq.com ───────┤
 Pico 2 W FlatSat (HIL) ─┘   telemetry up, commands down     └─> Grafana Cloud console (instructor projector)
```

Topics: `cdlab/v1/<MISSION>/<CALLSIGN>/tlm` (telemetry, JSON, 1 per second),
`.../evt` (events: AOS, ACK, NAK, AUTO_SAFE, LOS) and `.../cmd` (commands: PING, SAFE, NOMINAL, LED_TEST).

## Instructor quick start

1. **Publish Mission Control.** Push this repo to GitHub, then Settings → Pages → Deploy from branch → `main`, folder `/docs`.
   Your page will be `https://<your-user>.github.io/countdown-demo/`. Test it with `?demo=1` on the end.
2. **Publish the Wokwi project.** Follow `wokwi/README.md`. Share the link with students; they do not need an account.
3. **Set up Grafana Cloud.** Follow `ground/grafana/README.md`.
4. **Flash the FlatSats.** Install MicroPython for the Pico 2 W
   ([micropython.org/download/RPI_PICO2_W](https://micropython.org/download/RPI_PICO2_W/)), then copy the five files in
   `flight/` to the board with Thonny or `mpremote cp flight/*.py :`. Edit `WIFI_NETWORKS` in `config.py`
   to include your 2.4 GHz hotspot.
5. **Rehearse.** `pip install paho-mqtt`, then `python tools/fake_spacecraft.py --callsign TEST-1 --fault battery`
   and watch it on Mission Control and Grafana.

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

## Privacy

The demo broker is public. Telemetry carries sensor numbers and a made-up callsign only. Never put a student's
name in a callsign. Students need no accounts: Wokwi runs without sign-in and Mission Control is a public page.

Third-party code: `flight/mqtt_simple.py` is umqtt.simple from micropython-lib (MIT).
