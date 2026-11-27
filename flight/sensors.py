# DM-1 sensor drivers. Each read returns None when the sensor does not answer,
# so an unplugged wire shows up as NO DATA instead of crashing the spacecraft.

import time
from machine import Pin, ADC, I2C

try:
    import dht
except ImportError:  # some builds lack dht; THERMAL will report NO DATA
    dht = None

VREF = 3.3


class IMU:
    """MPU6050 accelerometer + gyroscope on I2C (address 0x68)."""

    ADDR = 0x68

    def __init__(self, sda, scl):
        self.i2c = I2C(0, sda=Pin(sda), scl=Pin(scl), freq=400000)
        self.ok = False
        self._wake()

    def _wake(self):
        try:
            self.i2c.writeto_mem(self.ADDR, 0x6B, b"\x00")  # leave sleep mode
            self.ok = True
        except OSError:
            self.ok = False

    @staticmethod
    def _s16(hi, lo):
        v = (hi << 8) | lo
        return v - 65536 if v > 32767 else v

    def read(self):
        """Return (ax, ay, az in g, gx, gy, gz in deg/s, temp in C) or None."""
        if not self.ok:
            self._wake()
            if not self.ok:
                return None
        try:
            b = self.i2c.readfrom_mem(self.ADDR, 0x3B, 14)
        except OSError:
            self.ok = False
            return None
        s = self._s16
        ax, ay, az = s(b[0], b[1]) / 16384, s(b[2], b[3]) / 16384, s(b[4], b[5]) / 16384
        t = s(b[6], b[7]) / 340 + 36.53
        gx, gy, gz = s(b[8], b[9]) / 131, s(b[10], b[11]) / 131, s(b[12], b[13]) / 131
        return ax, ay, az, gx, gy, gz, t


class Thermal:
    """DHT22 air temperature and humidity. The DHT22 can only be read every 2 seconds."""

    def __init__(self, pin):
        self.sensor = dht.DHT22(Pin(pin)) if dht else None
        self.last = None
        self.last_ms = None

    def read(self):
        """Return (temp C, humidity %) or None."""
        if self.sensor is None:
            return None
        now = time.ticks_ms()
        if self.last_ms is not None and time.ticks_diff(now, self.last_ms) < 2000:
            return self.last
        self.last_ms = now
        try:
            self.sensor.measure()
            self.last = (self.sensor.temperature(), self.sensor.humidity())
        except OSError:
            self.last = None
        return self.last


class SunSensor:
    """Light-sensor module on an analog pin. More light = lower voltage on AO."""

    def __init__(self, pin):
        self.adc = ADC(Pin(pin))

    def read(self):
        """Return sunlight as 0-100 percent."""
        v = self.adc.read_u16() / 65535
        return round(max(0.0, min(1.0, 1.0 - v)) * 100)


class Battery:
    """Battery voltage through a 2:1 divider (or the battery knob on the bench)."""

    def __init__(self, pin, scale):
        self.adc = ADC(Pin(pin))
        self.scale = scale

    def read(self):
        return round(self.adc.read_u16() / 65535 * VREF * self.scale, 2)


def cpu_temp():
    """Temperature of the Pico's own chip, deg C."""
    try:
        v = ADC(4).read_u16() / 65535 * VREF
        return round(27 - (v - 0.706) / 0.001721, 1)
    except Exception:
        return None
