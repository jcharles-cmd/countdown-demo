# DM-1 flight software for the Countdown Demo FlatSat.
# Runs unchanged in the Wokwi simulator (SIL) and on a Raspberry Pi Pico 2 W (HIL).
#
# At power-on the spacecraft waits in the "dispenser" until the Remove Before Flight tag is pulled
# (separation). Then, like a real CubeSat, it waits before deploying its antenna and before
# turning on its radio (config.DEPLOY_WAIT_S, config.RADIO_WAIT_S).
#
# Every second the spacecraft:
#   1. reads its sensors and runs the battery heater thermostat,
#   2. judges its own health against limits (health.py),
#   3. sends a telemetry packet to mission control over MQTT,
#   4. listens for commands: PING (one long beep), SAFE, NOMINAL, LED_TEST (LEDs blink).

import time
import json
import gc
import os

import network
from machine import Pin

import config
import health
import sensors
from mqtt_simple import MQTTClient

FSW_VERSION = "DM1-FSW 1.1"
LOOP_MS = 100  # inner loop: LEDs and command polling at 10 Hz


def rand_hex(n):
    try:
        return "".join("%02X" % b for b in os.urandom(n))
    except Exception:
        return "%0*X" % (2 * n, time.ticks_us() & ((1 << (8 * n)) - 1))


def tls_context():
    """Encrypted link for the private broker. The Pico does not check the server's certificate
    (no certificate store on board), so the link is private from eavesdroppers but trusts the host name."""
    import ssl
    ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
    try:
        ctx.check_hostname = False  # CPython (tests) needs this before CERT_NONE; MicroPython has no such field
    except AttributeError:
        pass
    ctx.verify_mode = ssl.CERT_NONE
    return ctx


def clean_callsign(raw):
    ok = "ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789-"
    cs = "".join(c for c in str(raw).upper() if c in ok)[:12]
    if not cs or cs == "CHANGE-ME":
        suffix = rand_hex(2)
        print("!! Set CALLSIGN in config.py. Flying as UNNAMED-" + suffix + " for now.")
        cs = "UNNAMED-" + suffix
    return cs


class Spacecraft:
    def __init__(self):
        self.callsign = clean_callsign(config.CALLSIGN)
        root = "%s/%s/%s" % (config.TOPIC_ROOT, config.MISSION, self.callsign)
        self.t_tlm = root + "/tlm"
        self.t_cmd = root + "/cmd"
        self.t_evt = root + "/evt"

        self.mode = "NOMINAL"
        self.seq = 0
        self.boot_ms = time.ticks_ms()
        self.red_power_count = 0
        self.led_test_until = 0

        self.green = Pin(config.PIN_LED_GREEN, Pin.OUT)
        self.red = Pin(config.PIN_LED_RED, Pin.OUT)
        self.imu = sensors.IMU(config.PIN_SDA, config.PIN_SCL)
        self.thermal = sensors.Thermal(config.PIN_DHT)
        self.sun = sensors.SunSensor(config.PIN_SUN)
        self.battery = sensors.Battery(config.PIN_BAT, config.BAT_SCALE)
        self.bat_temp = sensors.BatteryTemp(config.PIN_BAT_TEMP)
        self.heater_led = Pin(config.PIN_LED_HEATER, Pin.OUT)
        self.heater = False
        self.sep = sensors.SeparationSwitch(config.PIN_SEP, config.SEP_TAG_IN_LEVEL)
        self.servo = sensors.Servo(config.PIN_SERVO)
        self.servo.angle(config.SERVO_STOWED)
        self.deployed = False
        self.buzzer = sensors.Buzzer(config.PIN_BUZZER)
        self.backlog = []  # events recorded during radio silence, sent at first contact

        self.wlan = network.WLAN(network.STA_IF)
        self.mqtt = None
        self.next_link_try = 0
        self.wifi_ssid = None  # network being joined
        self.wifi_since = 0
        self.wifi_queue = []
        self.wifi_cycle = False
        self.rssi_ok = True
        self.last_tlm = {"h_all": health.GREEN}

    # ---------------------------------------------------------------- time
    def met(self):
        """Mission elapsed time in seconds since separation (power-on if no tag is fitted)."""
        return time.ticks_diff(time.ticks_ms(), self.boot_ms) / 1000

    @staticmethod
    def met_str(s):
        s = int(s)
        return "T+%02d:%02d:%02d" % (s // 3600, (s // 60) % 60, s % 60)

    # ---------------------------------------------------------------- launch
    def wait_for_separation(self):
        """Stay in the dispenser, radio off, until the Remove Before Flight tag is pulled."""
        if self.sep.tag_in():
            print("LAUNCH: in the dispenser. Remove Before Flight tag is IN. Radio and antenna stay off.")
            print("LAUNCH: pull the tag to separate from the rocket.")
            last = time.ticks_ms()
            while self.sep.tag_in():
                if time.ticks_diff(time.ticks_ms(), last) >= 5000:
                    last = time.ticks_ms()
                    print("LAUNCH: waiting for separation...")
                time.sleep_ms(50)
        self.boot_ms = time.ticks_ms()  # mission clock starts at separation
        print("LAUNCH: SEPARATION! Mission clock started. Antenna deploys at T+%ds, radio on at T+%ds." % (
            config.DEPLOY_WAIT_S, config.RADIO_WAIT_S))
        self.event("SEPARATION")

    def radio_silent(self):
        return self.met() < config.RADIO_WAIT_S

    def deploy(self):
        """Swing the antenna out once the deploy wait is over."""
        if self.deployed or self.met() < config.DEPLOY_WAIT_S:
            return
        self.servo.angle(config.SERVO_DEPLOYED)
        self.deployed = True
        print("DEPLOY: antenna deployed at", self.met_str(self.met()))
        self.event("ANTENNA_DEPLOYED")

    # ---------------------------------------------------------------- comms
    def connect_wifi(self):
        """Join Wi-Fi without stopping telemetry. Called every loop; returns True once Wi-Fi is up.

        Joining can take a while, above all on the simulator's shared Wokwi-GUEST network, so the
        join keeps going in the background while the spacecraft keeps flying. A network gets
        config.WIFI_JOIN_S seconds before the next one in the list is tried.
        """
        self.wlan.active(True)
        if self.wlan.isconnected():
            if self.wifi_ssid:
                print("COMMS: Wi-Fi up on", self.wifi_ssid, self.wlan.ifconfig()[0])
                self.wifi_ssid = None
            return True
        now = time.ticks_ms()
        if self.wifi_ssid:
            failed = self.wlan.status() < 0  # wrong password, no network or join failed
            waited = time.ticks_diff(now, self.wifi_since) / 1000
            if not failed and waited < config.WIFI_JOIN_S:
                return False  # still joining
            if failed or len(self.wifi_queue) > 0 or not self.wifi_cycle:
                print("COMMS: no Wi-Fi on %s (status %d). Telemetry continues on this serial screen only."
                      % (self.wifi_ssid, self.wlan.status()))
            else:
                print("COMMS: still joining %s after %d s..." % (self.wifi_ssid, waited))
                self.wifi_since = now
                return False
        if not self.wifi_queue:
            try:
                seen = [n[0].decode() for n in self.wlan.scan()]
            except Exception:
                seen = []
            self.wifi_queue = [n for n in config.WIFI_NETWORKS if not seen or n[0] in seen] or list(config.WIFI_NETWORKS)
            self.wifi_cycle = len(self.wifi_queue) == 1  # only one network in reach: keep waiting on it
        ssid, pw = self.wifi_queue.pop(0)
        print("COMMS: joining Wi-Fi", ssid)
        self.wlan.connect(ssid, pw)
        self.wifi_ssid = ssid
        self.wifi_since = now
        if self.wlan.isconnected():
            print("COMMS: Wi-Fi up on", ssid, self.wlan.ifconfig()[0])
            self.wifi_ssid = None
            return True
        return False

    def connect_mqtt(self):
        cid = "%s-%s" % (self.callsign, rand_hex(3))
        kw = {}
        if config.MQTT_USER:
            kw["user"] = config.MQTT_USER
            kw["password"] = config.MQTT_PASS
        if config.TLS:
            kw["ssl"] = tls_context()
        c = MQTTClient(cid, config.BROKER, port=config.PORT, keepalive=30, **kw)
        c.set_last_will(self.t_evt, json.dumps({"sc": self.callsign, "evt": "LOS"}))
        c.set_callback(self.on_command)
        c.connect(timeout=10)
        c.subscribe(self.t_cmd)
        self.mqtt = c
        self.event("AOS", fsw=FSW_VERSION)
        print("COMMS: AOS - connected to ground at", config.BROKER, "(private, TLS)" if config.TLS else "(PUBLIC test broker)")
        # Play back what happened during radio silence, like stored telemetry on a real first pass.
        backlog, self.backlog = self.backlog, []
        for msg in backlog:
            msg["stored"] = 1
            self.send(self.t_evt, msg)
        self.buzzer.chirp(1)  # beacon heard

    def link(self):
        """Bring the link up if it is down. Wi-Fi is checked every loop; the broker every 10 seconds."""
        if self.mqtt or self.radio_silent():
            return
        try:
            if not self.connect_wifi():
                return
            now = time.ticks_ms()
            if time.ticks_diff(now, self.next_link_try) < 0:
                return
            self.next_link_try = time.ticks_add(now, 10000)
            self.connect_mqtt()
        except Exception as e:
            print("COMMS: ground link failed:", e)
            self.mqtt = None

    def drop_link(self, why):
        print("COMMS: LOS -", why)
        self.mqtt = None

    def send(self, topic, payload):
        if not self.mqtt:
            return
        try:
            self.mqtt.publish(topic, json.dumps(payload))
        except Exception as e:
            self.drop_link(e)

    def event(self, name, **extra):
        msg = {"sc": self.callsign, "evt": name, "met": round(self.met(), 1), "mode": self.mode}
        msg.update(extra)
        if not self.mqtt and name in ("SEPARATION", "ANTENNA_DEPLOYED"):
            self.backlog.append(msg)
            return
        self.send(self.t_evt, msg)

    def poll_commands(self):
        if not self.mqtt:
            return
        try:
            self.mqtt.check_msg()
        except Exception as e:
            self.drop_link(e)

    # ---------------------------------------------------------------- commands
    def on_command(self, topic, msg):
        cmd = msg.decode().strip().upper() if isinstance(msg, bytes) else str(msg).upper()
        print("CMD  : received", cmd)
        if cmd == "PING":
            self.event("ACK", cmd=cmd)
            self.buzzer.chirp(1, 400)  # one long beep: "I hear you" (AOS is a short beep, SAFE two)
        elif cmd == "SAFE":
            entering = self.mode != "SAFE"
            self.mode = "SAFE"
            self.event("ACK", cmd=cmd)
            if entering:
                self.buzzer.chirp(2)
        elif cmd == "NOMINAL":
            self.mode = "NOMINAL"
            self.red_power_count = 0
            self.event("ACK", cmd=cmd)
        elif cmd == "LED_TEST":
            self.led_test_until = time.ticks_add(time.ticks_ms(), 3000)
            self.event("ACK", cmd=cmd)
        else:
            self.event("NAK", cmd=cmd, why="unknown command")

    # ---------------------------------------------------------------- telemetry
    def collect(self):
        self.seq += 1
        t = {"sc": self.callsign, "seq": self.seq, "met": round(self.met(), 1), "mode": self.mode}

        t["bat_v"] = self.battery.read()

        th = self.thermal.read()
        t["air_c"] = th[0] if th else None
        t["rh"] = th[1] if th else None

        imu = self.imu.read()
        if imu:
            ax, ay, az, gx, gy, gz, imu_c = imu
            t["ax"], t["ay"], t["az"] = round(ax, 2), round(ay, 2), round(az, 2)
            t["rate"] = round((gx * gx + gy * gy + gz * gz) ** 0.5, 1)
            t["imu_c"] = round(imu_c, 1)
        else:
            t["rate"] = None

        t["bat_c"] = self.bat_temp.read()
        self.thermostat(t["bat_c"])
        t["heater"] = 1 if self.heater else 0
        t["ant"] = 1 if self.deployed else 0

        t["sun"] = self.sun.read()
        t["lit"] = 1 if t["sun"] >= 40 else 0
        t["cpu_c"] = sensors.cpu_temp()

        t["rssi"] = self.read_rssi()
        t["mem"] = gc.mem_free()

        health.evaluate(t)
        # COMMS: no ground link is RED; link up without a signal reading is GREEN.
        if self.radio_silent():
            t["h_com"] = health.GREEN  # radio off on purpose (launch rules), not a fault
            t["radio"] = "SILENT"
        elif not self.mqtt:
            t["h_com"] = health.RED
        elif t["rssi"] is None:
            t["h_com"] = health.GREEN
        t["h_all"] = health.worst(t["h_pwr"], t["h_thm"], t["h_adcs"], t["h_com"])
        return t

    def read_rssi(self):
        """Signal strength in dBm, or None. Some radios (and the Wokwi simulator) can't report it:
        the read hangs about a second and returns nonsense, so after one bad read we stop asking."""
        if not self.rssi_ok or not self.wlan.isconnected():
            return None
        t0 = time.ticks_ms()
        try:
            v = self.wlan.status("rssi")
        except Exception:
            v = None
        if v is None or not (-120 <= v < 0) or time.ticks_diff(time.ticks_ms(), t0) > 500:
            self.rssi_ok = False
            print("COMMS: this radio gives no signal-strength reading; COM shows the ground link only.")
            return None
        return v

    def thermostat(self, bat_c):
        """Battery heater: on when cold, off when warm (two set points so it doesn't flicker)."""
        if bat_c is None:
            on = False  # no reading: leave the heater off rather than cook the battery
        elif bat_c < config.HEATER_ON_BELOW:
            on = True
        elif bat_c > config.HEATER_OFF_ABOVE:
            on = False
        else:
            on = self.heater
        if on != self.heater:
            self.heater = on
            print("THERM: battery heater", "ON" if on else "OFF", "(battery %s)" % self.fmt(bat_c, "C"))
            self.event("HEATER_ON" if on else "HEATER_OFF", bat_c=bat_c)
        self.heater_led.value(1 if self.heater else 0)

    def protect(self, t):
        """Auto-safe: if POWER stays RED, the spacecraft puts itself in SAFE mode."""
        if t["h_pwr"] == health.RED:
            self.red_power_count += 1
        else:
            self.red_power_count = 0
        if self.mode == "NOMINAL" and self.red_power_count >= config.AUTO_SAFE_AFTER:
            self.mode = "SAFE"
            t["mode"] = "SAFE"
            print("FDIR : POWER red for %d packets -> SAFE mode" % self.red_power_count)
            self.event("AUTO_SAFE", why="POWER red", bat_v=t["bat_v"])
            self.buzzer.chirp(2)

    @staticmethod
    def fmt(v, unit, nd=1):
        return "--" if v is None else ("%." + str(nd) + "f%s") % (v, unit)

    def show(self, t):
        n = health.NAMES
        print("%s %s #%d %s | PWR %s %s | THM %s %s BATT %s HTR %s | ADCS %s %s | SUN %d%% %s | ANT %s | COM %s | ALL %s" % (
            self.met_str(t["met"]), self.callsign, t["seq"], t["mode"],
            self.fmt(t["bat_v"], "V", 2), n[t["h_pwr"]],
            self.fmt(t["air_c"], "C"), n[t["h_thm"]],
            self.fmt(t["bat_c"], "C"), "ON" if t["heater"] else "OFF",
            self.fmt(t["rate"], "dps"), n[t["h_adcs"]],
            t["sun"], "LIT" if t["lit"] else "ECLIPSE",
            "OUT" if t["ant"] else "STOWED",
            "SILENT" if t.get("radio") == "SILENT" else n[t["h_com"]], n[t["h_all"]]))

    # ---------------------------------------------------------------- lights
    def lights(self, tick):
        if time.ticks_diff(self.led_test_until, time.ticks_ms()) > 0:
            on = tick % 2
            self.green.value(on)
            self.red.value(1 - on)
            self.heater_led.value(on)
            return
        self.heater_led.value(1 if self.heater else 0)
        h = self.last_tlm["h_all"]
        blink = (tick // 5) % 2  # 1 Hz blink
        if self.mode == "SAFE":
            self.green.value(0)
            self.red.value(1 if tick % 20 < 2 else 0)  # short red flash every 2 s
        elif h == health.GREEN:
            self.green.value(1)
            self.red.value(0)
        elif h == health.RED:
            self.green.value(0)
            self.red.value(1)
        else:  # YELLOW or NO DATA
            self.green.value(blink)
            self.red.value(0)

    # ---------------------------------------------------------------- main loop
    def step(self):
        self.deploy()
        t = self.collect()
        self.protect(t)
        self.last_tlm = t
        self.show(t)
        self.send(self.t_tlm, t)

    def run(self, max_steps=None):
        print("=" * 60)
        print(FSW_VERSION, "| spacecraft", self.callsign, "| mission", config.MISSION)
        if not config.TLS:
            print("!! No broker_login.py: using the PUBLIC test broker. Fine for a bench test only.")
        print("Telemetry topic:", self.t_tlm)
        print("=" * 60)
        self.wait_for_separation()
        steps = 0
        tick = 0
        next_tlm = time.ticks_ms()
        while max_steps is None or steps < max_steps:
            self.link()
            if time.ticks_diff(time.ticks_ms(), next_tlm) >= 0:
                period = config.PERIOD_SAFE if self.mode == "SAFE" else config.PERIOD_NOMINAL
                next_tlm = time.ticks_add(time.ticks_ms(), int(period * 1000))
                self.step()
                steps += 1
            self.poll_commands()
            self.lights(tick)
            tick += 1
            time.sleep_ms(LOOP_MS)


if __name__ == "__main__":
    Spacecraft().run()
