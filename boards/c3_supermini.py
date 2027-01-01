
BOARD = {
    "name": "c3-supermini",
    "chip": "esp32-c3",
    "flash_mb": 4,

    "display": {
        "enabled": False,
    },

    "led": {
        "enabled": True,
        "pin": 8,
        "active_low": True,
    },

    "i2c": {
        "id": 0,
        "scl": 9,
        "sda": 7,
        "freq": 100000,
    },

    "reserved_pins": {
        9: "I2C_SCL",
        7: "I2C_SDA",
    },
}
