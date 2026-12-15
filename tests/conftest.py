"""Fake MicroPython hardware so the flight software can be tested on a laptop (pure SIL).

The fakes stand in for `machine`, `network`, `dht`, MicroPython's extra `time`
functions and `gc.mem_free`. Tests change FAKE values to inject faults.
"""
import gc
import os
import sys
import time
import types

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "flight"))

# Values the fake sensors return. Tests edit these.
FAKE = {
    "adc": {26: 0.24, 27: 0.5, 28: 0.73, 4: 0.214},  # fraction of 3.3 V per pin (27: 0.5 = 25 C)
    "pins": {},  # input pin levels, e.g. {16: 1} = Remove Before Flight tag in
    "imu_present": True,
    "gyro_dps": (0.0, 0.0, 0.0),
    "dht": (24.0, 40.0),  # None = unplugged
    "wifi": True,
}

# ---- time: MicroPython extras --------------------------------------------
_t0 = time.monotonic()
time.ticks_ms = lambda: int((time.monotonic() - _t0) * 1000)
time.ticks_us = lambda: int((time.monotonic() - _t0) * 1e6)
time.ticks_diff = lambda a, b: a - b
time.ticks_add = lambda a, b: a + b
time.sleep_ms = lambda ms: None  # run fast in tests
gc.mem_free = lambda: 150000

# ---- machine ---------------------------------------------------------------
machine = types.ModuleType("machine")


class Pin:
    OUT = 1
    IN = 0
    PULL_DOWN = 2

    def __init__(self, n, mode=None, pull=None):
        self.n = n
        self.mode = mode
        self._v = 0

    def value(self, v=None):
        if v is None:
            if self.mode == Pin.IN:
                return FAKE["pins"].get(self.n, 0)
            return self._v
        self._v = v


class PWM:
    log = []  # (pin, duty) for every duty change

    def __init__(self, pin):
        self.n = pin.n
        self.duty = 0

    def freq(self, f):
        self.f = f

    def duty_u16(self, d):
        self.duty = d
        PWM.log.append((self.n, d))


class ADC:
    def __init__(self, pin):
        self.n = pin.n if isinstance(pin, Pin) else pin

    def read_u16(self):
        return int(FAKE["adc"][self.n] * 65535)


def _s16(v):
    v = int(v)
    return (v & 0xFFFF).to_bytes(2, "big")


class I2C:
    def __init__(self, bus, sda=None, scl=None, freq=None):
        pass

    def writeto_mem(self, addr, reg, data):
        if not FAKE["imu_present"]:
            raise OSError(19)

    def readfrom_mem(self, addr, reg, n):
        if not FAKE["imu_present"]:
            raise OSError(19)
        gx, gy, gz = FAKE["gyro_dps"]
        raw = [0, 0, 16384, int((25 - 36.53) * 340), gx * 131, gy * 131, gz * 131]
        return b"".join(_s16(v) for v in raw)


machine.Pin, machine.ADC, machine.I2C, machine.PWM = Pin, ADC, I2C, PWM
sys.modules["machine"] = machine

# ---- dht ---------------------------------------------------------------------
dht = types.ModuleType("dht")


class DHT22:
    def __init__(self, pin):
        pass

    def measure(self):
        if FAKE["dht"] is None:
            raise OSError(110)

    def temperature(self):
        return FAKE["dht"][0]

    def humidity(self):
        return FAKE["dht"][1]


dht.DHT22 = DHT22
sys.modules["dht"] = dht

# ---- network -----------------------------------------------------------------
network = types.ModuleType("network")
network.STA_IF = 0


class WLAN:
    def __init__(self, i):
        self._up = False

    def active(self, a=None):
        return True

    def scan(self):
        return [(b"Wokwi-GUEST", b"", 6, -40, 0, 0)]

    connects = 0

    def connect(self, ssid, pw):
        WLAN.connects += 1
        self._tried = True
        self._wait = FAKE.get("wifi_after", 0)  # polls before the join finishes
        self._up = FAKE["wifi"] and self._wait == 0

    def isconnected(self):
        if not self._up and self._tried and FAKE["wifi"] and self._wait > 0:
            self._wait -= 1
            self._up = self._wait == 0
        return self._up

    def ifconfig(self):
        return ("10.0.0.2", "255.255.255.0", "10.0.0.1", "8.8.8.8")

    def status(self, what=None):
        if what == "rssi":
            return FAKE.get("rssi", -52)
        if self._up:
            return 3  # link up
        if self._tried and FAKE["wifi"]:
            return 1  # joining
        return -2 if self._tried else 0  # no network / down

    _tried = False


network.WLAN = WLAN
sys.modules["network"] = network


# ---- fake MQTT client ------------------------------------------------------------
class FakeMQTT:
    instances = []

    def __init__(self, client_id, server, port=0, keepalive=0, **kw):
        self.client_id = client_id
        self.server, self.port, self.kw = server, port, kw
        self.published = []
        self.subscribed = []
        self.cb = None
        self.inbox = []
        FakeMQTT.instances.append(self)

    def set_last_will(self, topic, msg, retain=False, qos=0):
        self.will = (topic, msg)

    def set_callback(self, cb):
        self.cb = cb

    def connect(self, clean_session=True, timeout=None):
        pass

    def subscribe(self, t):
        self.subscribed.append(t)

    def publish(self, topic, msg, retain=False, qos=0):
        self.published.append((topic, msg))

    def check_msg(self):
        if self.inbox:
            topic, msg = self.inbox.pop(0)
            self.cb(topic.encode(), msg.encode())
