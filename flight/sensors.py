# DM-1 sensor drivers. Each read returns None when the sensor does not answer,
# so an unplugged wire shows up as NO DATA instead of crashing the spacecraft.

import time
import math
from machine import Pin, ADC, I2C, PWM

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
    """Light sensor on an analog pin. More light = lower voltage.
    FlatSat: 10 kOhm from 3V3 to GP26, photoresistor from GP26 to GND (a voltage divider).
    The old light-sensor module's AO pin works the same way."""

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


class BatteryTemp:
    """10 kOhm NTC thermistor (B = 3950) taped to the battery.
    FlatSat: 10 kOhm from 3V3 to GP27, thermistor from GP27 to GND.
    Returns deg C, or None when the thermistor is unplugged or shorted."""

    R_FIXED = 10000
    R0 = 10000
    T0 = 298.15
    BETA = 3950

    def __init__(self, pin):
        self.adc = ADC(Pin(pin))

    def read(self):
        v = self.adc.read_u16() / 65535
        if v < 0.02 or v > 0.98:
            return None
        r = self.R_FIXED * v / (1 - v)
        t = 1 / (1 / self.T0 + math.log(r / self.R0) / self.BETA) - 273.15
        return round(t, 1)


class SeparationSwitch:
    """Remove Before Flight tag: the kit's slide switch (middle leg on the pin), as in the simulator.
    With nothing wired, the pull-down reads 0, so the spacecraft separates at power-on as before."""

    def __init__(self, pin, tag_in_level):
        self.pin = Pin(pin, Pin.IN, Pin.PULL_DOWN)
        self.tag_in_level = tag_in_level

    def tag_in(self):
        return self.pin.value() == self.tag_in_level


class Servo:
    """Antenna deploy servo (SG90): 50 Hz pulses, 0.5 ms = 0 deg, 2.5 ms = 180 deg."""

    def __init__(self, pin):
        self.pwm = PWM(Pin(pin))
        self.pwm.freq(50)

    def angle(self, deg):
        ms = 0.5 + 2.0 * max(0, min(180, deg)) / 180
        self.pwm.duty_u16(int(ms / 20 * 65535))


class Buzzer:
    """Beacon buzzer. A 2 kHz tone works for both the kit's active and passive buzzers."""

    def __init__(self, pin):
        self.pwm = PWM(Pin(pin))
        self.pwm.duty_u16(0)

    def chirp(self, n=1, ms=120):
        for i in range(n):
            self.pwm.freq(2000)
            self.pwm.duty_u16(32768)
            time.sleep_ms(ms)
            self.pwm.duty_u16(0)
            if i < n - 1:
                time.sleep_ms(ms)


def cpu_temp():
    """Temperature of the Pico's own chip, deg C."""
    try:
        v = ADC(4).read_u16() / 65535 * VREF
        return round(27 - (v - 0.706) / 0.001721, 1)
    except Exception:
        return None
