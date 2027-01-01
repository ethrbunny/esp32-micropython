
from displays.ssd1306 import SSD1306_I2C

_display = None


# --------------------------------------------------
# Initialize OLED
# --------------------------------------------------

def init(i2c, board=None, device_config=None):

    global _display

    # Board profile defaults
    board_cfg = {}
    if board is not None:
        board_cfg = board.get("display", {})

    width = board_cfg.get("width", 72)
    height = board_cfg.get("height", 40)

    # Device configuration overrides board defaults
    if device_config is not None:
        width = device_config.get_nested("display", "width", width)
        height = device_config.get_nested("display", "height", height)

    _display = SSD1306_I2C(width, height, i2c)

    _display.fill(0)
    _display.show()

    print("OLED resolution:", width, "x", height)

    return True


# --------------------------------------------------
# Display status
# --------------------------------------------------

def show_status(
    device_label=None,
    temperature=None,
    humidity=None,
    wifi_rssi=None,
    mqtt=False
):

    if _display is None:
        return

    _display.fill(0)

    if device_label:
        _display.text(device_label[:9], 0, 0)
    else:
        _display.text("ESP32", 0, 0)

    if temperature is not None:
        _display.text("T:{:.1f}C".format(temperature), 0, 8)

    if humidity is not None:
        _display.text("RH:{:.0f}%".format(humidity), 0, 16)

    if wifi_rssi is not None:
        _display.text("WiFi:{}dB".format(wifi_rssi), 0, 24)
    else:
        _display.text("WiFi:--", 0, 24)

    if mqtt:
        _display.text("MQTT:OK", 0, 32)
    else:
        _display.text("MQTT:--", 0, 32)

    _display.show()


# --------------------------------------------------
# Clear display
# --------------------------------------------------

def clear():

    if _display is not None:
        _display.fill(0)
        _display.show()

