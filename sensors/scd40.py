import time

import machine

class SCD40:
    ADDRESS = 0x62

    START_PERIODIC = b'\x21\xB1'
    STOP_PERIODIC = b'\x3F\x86'
    GET_SERIAL = b'\x36\x82'
    DATA_READY = b'\xE4\xB8'
    READ_MEASUREMENT = b'\xEC\x05'

    def __init__(self, i2c, address=ADDRESS):
        self.i2c = i2c
        self.address = address
        self.crc_errors = 0

        if address not in i2c.scan():
            raise OSError("SCD40 not found at 0x{:02X}".format(address))

    @staticmethod
    def _crc8(data):
        """
        Sensirion CRC-8.

        Polynomial: 0x31
        Initial value: 0xFF
        """
        crc = 0xFF

        for byte in data:
            crc ^= byte

            for _ in range(8):
                if crc & 0x80:
                    crc = ((crc << 1) ^ 0x31) & 0xFF
                else:
                    crc = (crc << 1) & 0xFF

        return crc

    def _check_crc(self, data, crc):
        """Check CRC and count failures."""
        if self._crc8(data) != crc:
            self.crc_errors += 1
            return False

        return True

    def start(self):
        """Start periodic measurements."""
        self.i2c.writeto(self.address, self.START_PERIODIC)
        time.sleep_ms(5000)

    def stop(self):
        """Stop periodic measurements."""
        self.i2c.writeto(self.address, self.STOP_PERIODIC)
        time.sleep_ms(500)

    def get_serial(self):
        """
        Return the 48-bit serial number.

        Returns None if a CRC error occurs.
        """
        self.i2c.writeto(self.address, self.GET_SERIAL)
        time.sleep_ms(1)

        data = self.i2c.readfrom(self.address, 9)

        for i in range(0, 9, 3):
            if not self._check_crc(data[i:i + 2], data[i + 2]):
                return None

        serial = (
            (data[0] << 40) |
            (data[1] << 32) |
            (data[3] << 24) |
            (data[4] << 16) |
            (data[6] << 8) |
            data[7]
        )

        return serial

    def _data_ready(self):
        self.i2c.writeto(self.address, self.DATA_READY)
        time.sleep_ms(1)

        data = self.i2c.readfrom(self.address, 3)
        print("Data-ready response:", data)

        if not self._check_crc(data[0:2], data[2]):
            print("Data-ready CRC error")
            return False

        status = (data[0] << 8) | data[1]
        ready = (status & 0x07FF) != 0

        print("Status:", hex(status), "Ready:", ready)
        return ready

    def read(self):
        """
        Return:
            (co2_ppm, temperature_c, humidity_percent)

        Returns (None, None, None) if no valid measurement
        is available.
        """
        if not self._data_ready():
            return None

        self.i2c.writeto(self.address, self.READ_MEASUREMENT)
        time.sleep_ms(1)

        data = self.i2c.readfrom(self.address, 9)

        # CO2
        if not self._check_crc(data[0:2], data[2]):
            return None

        # Temperature
        if not self._check_crc(data[3:5], data[5]):
            return None

        # Humidity
        if not self._check_crc(data[6:8], data[8]):
            return None

        co2 = (data[0] << 8) | data[1]

        temp_raw = (data[3] << 8) | data[4]
        humidity_raw = (data[6] << 8) | data[7]

        temperature = -45 + 175 * temp_raw / 65535
        humidity = 100 * humidity_raw / 65535

        return {"co2": co2, "temperature": temperature, "humidity": humidity}