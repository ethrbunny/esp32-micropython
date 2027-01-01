import time

import network
from machine import Pin

WIFI_SSID = "bad-kitties"
WIFI_PASSWORD = "smithersgivehimtheplague"



def connect_wifi(retries, txpower=12):
    led = Pin(8, Pin.OUT)
    led.on()
    time.sleep(1)

    wlan = network.WLAN(network.STA_IF)

    # Preserve an existing connection
    if wlan.isconnected():
        print("Wi-Fi already connected:", wlan.ifconfig())
        return wlan

    mac = wlan.config("mac")
    print("WiFi MAC:", ":".join("%02x" % b for b in mac))

    # Try requested power, then fall back to 12 dBm
    power_levels = [txpower]
    if txpower != 12:
        power_levels.append(12)

    for power in power_levels:
        print("Trying Wi-Fi TX power:", power)

        try:
            wlan.active(False)
            time.sleep(1)
            wlan.active(True)
            wlan.config(pm=0, txpower=power)

            for attempt in range(1, retries + 1):
                print("Connecting to Wi-Fi (attempt", attempt, ")")

                wlan.connect(WIFI_SSID, WIFI_PASSWORD)

                count = 0
                while not wlan.isconnected() and count < 40:
                    led.value(not led.value())
                    time.sleep(0.5)
                    print(".", end="")
                    count += 1

                print()

                if wlan.isconnected():
                    print("Wi-Fi connected")
                    print("TX power:", wlan.config("txpower"))
                    print("IP:", wlan.ifconfig()[0])
                    print("Channel:", wlan.config("channel"))
                    led.on()
                    return wlan

                print("Wi-Fi connection failed")
                wlan.disconnect()
                time.sleep(2)

        except Exception as e:
            print("Wi-Fi error:", repr(e))

    raise Exception("Unable to connect to Wi-Fi at requested or fallback power")
