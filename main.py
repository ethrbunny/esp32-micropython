
import time
import ujson
import machine
import os

from machine import Pin, I2C

from boards.loader import load_board
from sensors.sht3x import SHT3x
from sensors.scd40 import SCD40
from sensors.dht22 import DHT22
from sensors.bme680 import BME680
from sensors.bme688 import BME688
from sensors.ens160 import ENS160
from common.wifi import connect_wifi
from common.mqtt import MqttSend
from common.device_config import DeviceConfig

from software_version import SOFTWARE_VERSION


# --------------------------------------------------
# Device identity
# --------------------------------------------------

BOARD = load_board()
BOARD_TYPE = BOARD["name"]

HARDWARE_ID = ":".join(
    "%02x" % b for b in machine.unique_id()
)

MQTT_CLIENT_ID = (
    "esp32-" + HARDWARE_ID.replace(":", "")
).encode()

CONFIG_SERVER = "http://10.0.0.71:5001"

PYTHON_VERSION = os.uname().release

print("Hardware ID:", HARDWARE_ID)
print("Board:", BOARD_TYPE)
print("MQTT client ID:", MQTT_CLIENT_ID)


# --------------------------------------------------
# Sensor registry
# --------------------------------------------------
SENSOR_DRIVERS = {
    "sht3x": SHT3x,
    "scd40": SCD40,
    "dht22": DHT22,
    "bme680": BME680,
    "bme688": BME688,
    "ens160": ENS160
}
# --------------------------------------------------
# Configuration
# --------------------------------------------------

LOW_POWER_BOARDS = (
    "c3-fh4-oled",
    "c3-supermini"
)

CONFIG_CHECK_INTERVAL = 300000  # 5 minutes

device_config = DeviceConfig(CONFIG_SERVER, HARDWARE_ID)

print("Local config version:", device_config.version)


def load_settings():
    global SENSOR_TYPE
    global SAMPLE_INTERVAL
    global MQTT_TOPIC
    global SOURCE
    global MQTT_BROKER
    global MQTT_PORT
    global TXPOWER
    global DEVICE_LABEL
    global LOCATION

    SENSOR_TYPE = device_config.get("sensor", "dht22")
    LOCATION = device_config.get("location")

    SAMPLE_INTERVAL = device_config.get(
        "sampling_interval", 60
    )

    device_id = device_config.device_id

    if device_id:

        explicit_topic = device_config.get_nested(
            "mqtt", "topic", None
        )

        if explicit_topic:
            MQTT_TOPIC = explicit_topic
        else:
            topic_prefix = device_config.get_nested(
                "mqtt", "topic_prefix", "sensors"
            ).rstrip("/")

            MQTT_TOPIC = topic_prefix + "/" + device_id

        SOURCE = device_config.get(
            "source", device_id
        )

        DEVICE_LABEL = SOURCE

    else:
        MQTT_TOPIC = None
        SOURCE = None
        DEVICE_LABEL = None

    MQTT_BROKER = device_config.get_nested(
        "mqtt", "broker", "10.0.0.71"
    )

    MQTT_PORT = device_config.get_nested(
        "mqtt", "port", 1883
    )

    if BOARD_TYPE in LOW_POWER_BOARDS:
        TXPOWER = 10
    else:
        TXPOWER = device_config.get_nested(
            "wifi", "txpower", 12
        )


load_settings()

print("Sensor:", SENSOR_TYPE)
print("Source:", SOURCE)
print("MQTT topic:", MQTT_TOPIC)
print("Device label:", DEVICE_LABEL)
print("Initial TX power:", TXPOWER)


# --------------------------------------------------
# Initialize hardware
# --------------------------------------------------

i2c = I2C(
    BOARD["i2c"]["id"],
    scl=Pin(BOARD["i2c"]["scl"]),
    sda=Pin(BOARD["i2c"]["sda"]),
    freq=BOARD["i2c"]["freq"]
)

print("I2C devices:", [hex(x) for x in i2c.scan()])

# --------------------------------------------------
# Initialize sensor
# --------------------------------------------------

sensor_class = SENSOR_DRIVERS.get(SENSOR_TYPE)

if sensor_class is None:
    raise ValueError("Unsupported sensor: " + SENSOR_TYPE)

if SENSOR_TYPE == "dht22":
    sensor = sensor_class(pin=4)
else:

    sensor = sensor_class(i2c)

sensor.stop()
sensor.start()

print(SENSOR_TYPE, "initialized")

# --------------------------------------------------
# Connect Wi-Fi
# --------------------------------------------------

try:

    wlan = connect_wifi(
        retries=2,
        txpower=TXPOWER
    )

    wifi_connected = wlan.isconnected()

except Exception as e:

    print("Wi-Fi unavailable:", e)

    wlan = None
    wifi_connected = False


# --------------------------------------------------
# Initial configuration synchronization
# --------------------------------------------------

if wifi_connected:

    if device_config.check(
            python_version=PYTHON_VERSION,
            software_version=SOFTWARE_VERSION
    ):

        print(
            "New configuration saved:",
            device_config.version
        )

        print("Rebooting to apply configuration...")

        time.sleep(1)
        machine.reset()

    if not device_config.device_id:

        print("ERROR: Device discovery failed.")
        print("MQTT will not start without a registered device ID.")

        wifi_connected = False

    else:

        load_settings()

        print(
            "Effective configuration version:",
            device_config.version
        )


# --------------------------------------------------
# Initialize display
# --------------------------------------------------

display_module = None

if wifi_connected:

    DISPLAY_ENABLED = device_config.get_nested(
        "display",
        "enabled",
        BOARD.get("display", {}).get("enabled", False)
    )

    if DISPLAY_ENABLED:

        try:

            from displays import display as display_module

            if display_module.init(i2c, BOARD, device_config):
                print("OLED initialized")
            else:
                display_module = None
                print("OLED initialization failed")

        except Exception as e:
            print("Display initialization failed:", e)
            display_module = None

    else:
        print("No display configured")


def show_status(**kwargs):

    if display_module is not None:

        try:

            kwargs["device_label"] = DEVICE_LABEL

            display_module.show_status(**kwargs)

        except Exception as e:
            print("Display update failed:", e)


# --------------------------------------------------
# Connect MQTT
# --------------------------------------------------

mqtt = None

if wifi_connected:

    mqtt = MqttSend(
        client=MQTT_CLIENT_ID,
        broker=MQTT_BROKER,
        port=MQTT_PORT
    )

    print("MQTT connected:", mqtt.connected)


# --------------------------------------------------
# Configuration polling timer
# --------------------------------------------------

last_config_check = time.ticks_ms()


# --------------------------------------------------
# Main sensor loop
# --------------------------------------------------

if wifi_connected:

    while True:

        try:

            # --------------------------------------
            # Check central configuration
            # Every five minutes
            # --------------------------------------

            if time.ticks_diff(
                time.ticks_ms(),
                last_config_check
            ) >= CONFIG_CHECK_INTERVAL:

                last_config_check = time.ticks_ms()

                print("Checking central configuration...")

                if device_config.check(
                        python_version=PYTHON_VERSION,
                        software_version=SOFTWARE_VERSION
                ):

                    print(
                        "Configuration updated:",
                        device_config.version
                    )

                    print("Rebooting to apply configuration...")

                    time.sleep(1)
                    machine.reset()


            # --------------------------------------
            # Read sensor
            # --------------------------------------

            readings = sensor.read()

            if readings is None:
                print("Sensor measurement not ready")
                time.sleep(1)
                continue

            # --------------------------------------
            # Build generic MQTT payload
            # --------------------------------------
            payload = {
                "board": BOARD_TYPE,
                "sensor": SENSOR_TYPE,
                "source": SOURCE,
                "hardware_id": HARDWARE_ID,
                "path": "mqtt"
            }

            payload.update(readings)
            payload["location"] = LOCATION

            msg = ujson.dumps(payload)

            # --------------------------------------
            # Publish MQTT
            # --------------------------------------

            if mqtt is None or not mqtt.connected or not MQTT_TOPIC:
                print("MQTT unavailable or topic not configured")
                published = False

            else:
                published = mqtt.sendmsg(
                    msg,
                    MQTT_TOPIC.encode()
                )

            if published:
                print("Published:", msg)
            else:
                print("Publish failed")


            # --------------------------------------
            # Update OLED
            # --------------------------------------

            wifi_rssi = wlan.status("rssi")

            show_status(
                temperature=readings.get("temperature"),
                humidity=readings.get("humidity"),
                wifi_rssi=wifi_rssi,
                mqtt=published
            )


        except Exception as e:

            print("Sensor/publish error:", e)

            show_status(
                wifi_rssi=wlan.status("rssi"),
                mqtt=False
            )


        time.sleep(SAMPLE_INTERVAL)


# --------------------------------------------------
# Wi-Fi failure recovery
# --------------------------------------------------

else:

    print("Wi-Fi unavailable; MQTT not started")

    show_status(mqtt=False)

    time.sleep(5)

    machine.reset()
