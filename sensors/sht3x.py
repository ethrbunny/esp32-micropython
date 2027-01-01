
import time


class SHT3x:
    ADDRESS = 0x44

    def __init__(self, i2c, address=ADDRESS):
        self.i2c = i2c
        self.address = address

        if address not in i2c.scan():
            raise OSError("SHT3x not found at 0x{:02X}".format(address))

    def start(self):
        pass

    def stop(self):
        pass

    def read(self):
        # High-repeatability measurement, clock stretching disabled
        self.i2c.writeto(self.address, b'\x24\x00')

        time.sleep_ms(20)

        data = self.i2c.readfrom(self.address, 6)

        if self._crc8(data[0:2]) != data[2]:
            raise OSError("Temperature CRC error")

        if self._crc8(data[3:5]) != data[5]:
            raise OSError("Humidity CRC error")

        raw_temp = (data[0] << 8) | data[1]
        raw_humidity = (data[3] << 8) | data[4]

        temperature = -45 + (175 * raw_temp / 65535)
        humidity = 100 * raw_humidity / 65535

        return {
            "temperature": temperature,
            "humidity": humidity
        }

    @staticmethod
    def _crc8(data):
        crc = 0xFF

        for byte in data:
            crc ^= byte

            for _ in range(8):
                if crc & 0x80:
                    crc = ((crc << 1) ^ 0x31) & 0xFF
                else:
                    crc = (crc << 1) & 0xFF

        return crc
