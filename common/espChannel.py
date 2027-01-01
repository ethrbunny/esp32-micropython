import network
import espnow
import json
import time
from machine import Pin

CHANNEL_FILE = "espnow_channel.txt"
DEFAULT_CHANNEL = 11


def load_channel():
    try:
        with open(CHANNEL_FILE, "r") as f:
            channel = int(f.read().strip())

        if 1 <= channel <= 13:
            return channel
    except (OSError, ValueError):
        pass

    return DEFAULT_CHANNEL


def save_channel(channel):
    try:
        with open(CHANNEL_FILE, "w") as f:
            f.write(str(channel))
    except OSError as ex:
        print("Could not save channel:", ex)


def setup_radio(channel):
    sta = network.WLAN(network.WLAN.IF_STA)
    sta.active(True)
    sta.disconnect()
    sta.config(pm=sta.PM_NONE)
    sta.config(channel=channel)

    e = espnow.ESPNow()
    e.active(True)

    return sta, e


def find_center(sta, e, channels):
    led = Pin(8, Pin.OUT)
    led.on()

    for channel in channels:
        print("Trying channel:", channel)
        sta.config(channel=channel)

        deadline = time.ticks_add(time.ticks_ms(), 1000)
        last_blink = time.ticks_ms()
        led_state = False

        while time.ticks_diff(deadline, time.ticks_ms()) > 0:

            # Blink LED every 250 ms
            if time.ticks_diff(time.ticks_ms(), last_blink) >= 250:
                led_state = not led_state
                led.value(led_state)
                last_blink = time.ticks_ms()

            host, msg = e.recv(100)

            if not msg:
                continue

            try:
                data = json.loads(msg)
            except (ValueError, TypeError):
                continue

            if data.get("type") == "beacon" and data.get("mac"):
                print("Found center on channel:", channel)
                led.on()
                return host, channel

    led.on()
    return None, None
