# DM-1 spacecraft configuration.
# This is the ONLY file students edit.

# 1. Name your spacecraft. Letters, numbers and dashes, up to 12 characters.
#    Use a made-up name, never your real name.  Examples: HALCON-1, NOVA-7
CALLSIGN = "CHANGE-ME"

# 2. Mission ID. Your instructor gives you this. Everyone in one session uses the same one.
MISSION = "DM1"

# --- Instructor settings below this line ---------------------------------

# Wi-Fi networks to try, in order. "Wokwi-GUEST" is the simulator's network.
# On real hardware, add the 2.4 GHz hotspot you bring to the session.
WIFI_NETWORKS = [
    ("Wokwi-GUEST", ""),
    ("DM1-GROUND", "change-this-password"),
]
# Seconds to wait for one network before trying the next. The Wokwi-GUEST network can be slow.
WIFI_JOIN_S = 30

# MQTT broker (the "ground network").
# Your private broker (EMQX Cloud Serverless or HiveMQ Cloud; both use TLS on port 8883)
# login lives in broker_login.py (copy broker_login_example.py and fill it in).
# That file never goes into the GitHub repo. With it, the link is encrypted (TLS) and needs a password.
# Without it, the spacecraft falls back to HiveMQ's shared public test broker, which anyone can read:
# fine for a quick bench test, not for a session with students.
BROKER = "broker.hivemq.com"
PORT = 1883
MQTT_USER = None
MQTT_PASS = None
TLS = False
try:
    from broker_login import HOST, USER, PASSWORD
    BROKER, PORT, MQTT_USER, MQTT_PASS, TLS = HOST, 8883, USER, PASSWORD, True
except ImportError:
    pass
TOPIC_ROOT = "cdlab/v1"

# Telemetry period in seconds.
PERIOD_NOMINAL = 1
PERIOD_SAFE = 5

# Pins on the Raspberry Pi Pico 2 W. These match the wiring card and the Wokwi diagram.
PIN_SDA = 4        # MPU6050 SDA (physical pin 6)
PIN_SCL = 5        # MPU6050 SCL (physical pin 7)
PIN_DHT = 15       # DHT22 data  (physical pin 20)
PIN_SUN = 26       # light sensor AO, ADC0 (physical pin 31)
PIN_BAT = 28       # battery sense, ADC2 (physical pin 34)
PIN_LED_GREEN = 14 # (physical pin 19)
PIN_LED_RED = 13   # (physical pin 17)
# Full-kit additions (Dec 2026). Each one is optional: leave it unwired and the spacecraft still flies.
PIN_SEP = 16       # separation switch: slide switch middle leg, Remove Before Flight tag (physical pin 21)
PIN_SERVO = 17     # antenna deploy servo, signal wire only (physical pin 22)
PIN_BUZZER = 18    # beacon buzzer, through the transistor (physical pin 24)
PIN_BAT_TEMP = 27  # battery thermistor divider, ADC1 (physical pin 32)
PIN_LED_HEATER = 12  # yellow HEATER LED (physical pin 16)

# --- Launch and separation (see the CubeSat Design Specification, rules 2.3.2, 2.4.4, 2.4.5) ---
# Real CubeSats stay switched off in the rocket's dispenser until a switch springs open at separation.
# Then they must wait 30 minutes before deploying antennas and 45 minutes before turning on the radio.
# The demo uses seconds instead of minutes. Set both to 0 to skip the waits on the bench.
DEPLOY_WAIT_S = 30
RADIO_WAIT_S = 45
# Pin level while the tag is IN (the spacecraft is still in the dispenser).
# Kit slide switch: middle leg to pin 21, outer legs to + and -. Slid toward + reads 1 = tag in.
# A kit micro switch works too: C to pin 21, NO to + (pressed = tag in).
# If you use a slot sensor that reads the other way, or the spacecraft "separates" with the tag in, change this to 0.
SEP_TAG_IN_LEVEL = 1

# --- Antenna servo angles (degrees) ---
SERVO_STOWED = 0
SERVO_DEPLOYED = 90

# --- Battery heater thermostat (deg C) ---
# Real heaters keep batteries above about 5 C. The demo set point is near room temperature,
# so a warm finger on the thermistor turns the heater off.
HEATER_ON_BELOW = 26.0
HEATER_OFF_ABOVE = 28.0

# The battery-sense pin reads half the battery voltage (a 2:1 divider, or the knob).
BAT_SCALE = 2.0

# Auto-safe: drop into SAFE mode after this many POWER-red packets in a row.
AUTO_SAFE_AFTER = 5
