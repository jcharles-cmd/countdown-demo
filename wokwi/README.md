# Publishing the DM-1 Wokwi project (once, about 10 minutes)

Students open your shared link and press Play. They do not need a Wokwi account.

1. Sign in at [wokwi.com](https://wokwi.com) (free account).
2. Open the MicroPython template for the Pico 2 W: <https://wokwi.com/projects/new/micropython-pi-pico-2w>.
3. Open its `diagram.json` tab and copy the value of `"env"` from the `board-pi-pico-2w` part.
4. Replace the template's `diagram.json` with `wokwi/diagram.json` from this repo, then paste the `env`
   value over `PASTE-FROM-TEMPLATE`.
5. Replace `main.py` with `flight/main.py`. Add five new files with the same names and contents:
   `config.py`, `health.py`, `sensors.py`, `mqtt_simple.py` and `broker_login.py` (use the tab menu → New file).
   `broker_login.py` is your filled-in copy of `flight/broker_login_example.py` with the **spacecraft** login,
   never the ground login: anyone with the share link can read it.
6. Press Play. The serial monitor should show `COMMS: AOS - connected to ground at <your cluster> (private, TLS)`
   and one telemetry line per second. Open Mission Control (signed in with the ground login): an
   `UNNAMED-xxxx` spacecraft appears.
7. Save the project, name it **DM-1 FlatSat (simulator)**, and copy the share link into the student guide.

## Launch in the simulator

The slide switch labeled REMOVE BEFORE FLIGHT is the same switch as on the FlatSat, with its tag. At Play, the serial
monitor says the tag is IN; slide the switch to separate. If it separates at once, the switch started on the
other side: that is fine, or Stop, slide it back and press Play again. The antenna servo swings out at T+30 s,
and the spacecraft connects (AOS) at T+45 s, with a beep.

## Fault injection in the simulator

Click a part while the simulation runs to change it:

| Click | Change | What mission control sees |
| --- | --- | --- |
| Battery knob | Turn it down | POWER yellow, then red; SAFE mode after 5 seconds |
| DHT22 | Temperature to 60 °C | THERMAL red |
| MPU6050 | Rotation X to 45 °/s | ADCS red (tumbling) |
| Light sensor | Lux to 1 | SUN shows ECLIPSE (a state, not a fault) |
| Thermistor (NTC) | Temperature to 30 °C, then back to 20 °C | HEATER OFF, then HEATER ON |

## If it does not connect

- The simulator's Wi-Fi (`Wokwi-GUEST`) is shared and sometimes slow. Stop and press Play again.
- If it prints `(PUBLIC test broker)`, the `broker_login.py` tab is missing or misnamed.
- If MQTT still fails, the spacecraft keeps flying and prints telemetry in the serial monitor. Run the lesson
  from the serial screen and use Mission Control with `?demo=1` on the projector.
