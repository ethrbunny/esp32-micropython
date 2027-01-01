
import time


class ENS160:
    ADDRESS = 0x52
    AHT_ADDRESS = 0x38

    REG_PART_ID = 0x00
    REG_OPMODE = 0x10
    REG_TEMP_IN = 0x13
    REG_RH_IN = 0x15
    REG_STATUS = 0x20

    MODE_IDLE = 0x01
    MODE_STANDARD = 0x02

    def __init__(self, i2c):
        self.i2c = i2c
        devices = i2c.scan()

        if self.AHT_ADDRESS not in devices:
            raise OSError("AHT21 not found at 0x38")
        if self.ADDRESS not in devices:
            raise OSError("ENS160 not found at 0x52")

        part_id = self._read16(self.REG_PART_ID)
        if part_id != 0x0160:
            raise RuntimeError(
                "ENS160 part ID incorrect: 0x{:04X}".format(part_id)
            )

        self.stop()
        self.start()

    def _write8(self, reg, value):
        self.i2c.writeto(self.ADDRESS, bytes([reg, value]))

    def _read(self, reg, length):
        self.i2c.writeto(self.ADDRESS, bytes([reg]))
        return self.i2c.readfrom(self.ADDRESS, length)

    def _read16(self, reg):
        data = self._read(reg, 2)
        return data[0] | (data[1] << 8)

    def start(self):
        self._write8(self.REG_OPMODE, self.MODE_STANDARD)
        time.sleep_ms(10)

    def stop(self):
        self._write8(self.REG_OPMODE, self.MODE_IDLE)
        time.sleep_ms(10)

    def _read_aht21(self):
        self.i2c.writeto(self.AHT_ADDRESS, b'\xAC\x33\x00')
        time.sleep_ms(80)

        data = self.i2c.readfrom(self.AHT_ADDRESS, 6)

        if data[0] & 0x80:
            raise RuntimeError("AHT21 measurement busy")

        raw_humidity = (
            (data[1] << 12) |
            (data[2] << 4) |
            (data[3] >> 4)
        )

        raw_temperature = (
            ((data[3] & 0x0F) << 16) |
            (data[4] << 8) |
            data[5]
        )

        humidity = raw_humidity * 100 / 1048576
        temperature = raw_temperature * 200 / 1048576 - 50

        return temperature, humidity

    def set_environment(self, temperature, humidity):
        temp_raw = int((temperature + 273.15) * 64)
        rh_raw = int(humidity * 512)

        self.i2c.writeto(
            self.ADDRESS,
            bytes([
                self.REG_TEMP_IN,
                temp_raw & 0xFF,
                (temp_raw >> 8) & 0xFF
            ])
        )

        self.i2c.writeto(
            self.ADDRESS,
            bytes([
                self.REG_RH_IN,
                rh_raw & 0xFF,
                (rh_raw >> 8) & 0xFF
            ])
        )

    def read(self):
        temperature, humidity = self._read_aht21()

        self.set_environment(temperature, humidity)

        data = self._read(self.REG_STATUS, 6)
        status = data[0]

        result = {
            "temperature": temperature,
            "humidity": humidity,
            "status": status,
            "validity": (status >> 2) & 0x03,
            "new_data": bool(status & 0x02),
        }

        # Only publish air-quality values when ENS160 data is valid.
        if result["validity"] == 0 and result["new_data"]:
            result.update({
                "aqi": data[1],
                "tvoc_ppb": data[2] | (data[3] << 8),
                "eco2_ppm": data[4] | (data[5] << 8),
            })

        return result
