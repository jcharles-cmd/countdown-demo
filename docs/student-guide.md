---
title: DM-1 Student Mission Guide
---

# DM-1 Countdown Demo Mission — Student Guide

**Your mission:** prove that your spacecraft can report its own health.

**Your role:** flight controller. You watch your spacecraft's numbers, call them out to FLIGHT (the flight
director), and say GO or NO-GO.

## Space in one minute

- **Space starts about 100 km up.** That is closer than many road trips.
- **An orbit is falling around Earth.** Go sideways fast enough (about 7.7 km/s, 28,000 km/h) and the ground
  curves away as fast as you fall. Try it in the [Orbit Sandbox](orbit.html).
- **The space station circles Earth every 93 minutes,** so it sees about 16 sunrises a day.
- **Space is hard on machines:** no air to carry heat away, big swings from sun to shadow, and radiation.
- **A CubeSat is a satellite built from 10 cm cubes.** Ours lies flat on a table so we can work on it: a **FlatSat**.

## Part 1 — Fly it in the simulator (SIL)

SIL means *software in the loop*: the real flight software runs on a simulated computer.

1. Open the simulator link your instructor gives you. No account needed.
2. Open `config.py`. Change `CALLSIGN = "CHANGE-ME"` to a made-up spacecraft name, like `"HALCON-1"`.
   Never use your real name.
3. Press the green **Play** button. Watch the serial screen: you should see `AOS`, then one line per second.
4. Find your spacecraft on **Mission Control**, on the big screen (or the shared screen on a video call).
5. **Inject a fault.** Turn the battery knob down. What happens to POWER? What does the spacecraft do after
   5 seconds? Ask FLIGHT to send `NOMINAL` once you fix it.

## Part 2 — Build the FlatSat (HIL)

HIL means *hardware in the loop*: the same flight software now runs on a real computer with real sensors.

| Step | Connect | To |
| --- | --- | --- |
| 1 | Red wire from Pico pin 36 (3V3) | the + rail |
| 2 | Black wire from Pico pin 38 (GND) | the − rail |
| 3 | IMU (motion sensor) SDA / SCL | Pico pins 6 / 7 |
| 4 | DHT22 (temperature) data | Pico pin 20 |
| 5 | Light sensor (sun) AO | Pico pin 31 |
| 6 | Battery knob middle leg | Pico pin 34 |
| 7 | Green LED (through 220 Ω) / red LED (through 220 Ω) | Pico pins 19 / 17 |

Every sensor also gets + and − from the rails. **Ask your instructor to check your wiring before you plug in USB.**

## Part 3 — Health check

When FLIGHT calls your position, answer like this:

> "FLIGHT, POWER. Battery four point eight volts, GREEN."

Then try these, one at a time, and call out what changed:

- **Eclipse:** cover the light sensor with your hand.
- **Tumble:** pick up the board and rotate it quickly.
- **Sensor failure:** your instructor unplugs the DHT22 data wire.

At the end, FLIGHT runs the **GO / NO-GO poll**. Every position GO means your spacecraft passed.

## Words mission control uses

| Word | Meaning |
| --- | --- |
| Telemetry | Numbers the spacecraft sends down |
| Command | An instruction we send up |
| AOS / LOS | Acquisition of signal / loss of signal |
| SAFE mode | The spacecraft protects itself and waits for orders |
| GO / NO-GO | Ready / not ready |
