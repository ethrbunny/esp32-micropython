BOARD = {
    "name": "c3-supermini-tft",
    "chip": "esp32-c3",
    "flash_mb": 4,

    "display": {
        "enabled": True,
        "driver": "st7789",
        "interface": "spi",
        "width": 240,
        "height": 320,
        "rotation": 0,

        "spi": {
            "id": 1,
            "sck": 6,
            "mosi": 7,
            "miso": 2,
            "baudrate": 20000000,
        },

        "pins": {
            "cs": 3,
            "dc": 4,
            "reset": 10,
            "backlight": None,
        },
    },

    "led": {
        "enabled": True,
        "pin": 8,
        "active_low": True,
    },

    "reserved_pins": {},
}