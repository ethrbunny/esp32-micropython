
BOARD = {
    "name": "c3-fh4-oled",
    "chip": "esp32-c3",
    "flash_mb": 4,

    "i2c": {
        "id": 0,
        "sda": 5,
        "scl": 6,
        "freq": 100000
    },

    "reserved_pins": {
        5: "I2C_SDA (OLED + sensors)",
        6: "I2C_SCL (OLED + sensors)"
    },

    "display": {
        "enabled": True,
        "driver": "display",
        "width": 72,
        "height": 40,
        "color_mode": "mono"
    },

    "led": {
        "pin": 8,
        "active_low": True
    }
}
