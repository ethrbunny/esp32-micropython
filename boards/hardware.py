from machine import Pin, I2C


def init_i2c(board):
    cfg = board["i2c"]

    i2c = I2C(
        cfg["id"],
        sda=Pin(cfg["sda"]),
        scl=Pin(cfg["scl"]),
        freq=cfg["freq"]
    )

    print("I2C initialized:", [hex(x) for x in i2c.scan()])

    return i2c