
"""BME688 temperature, humidity, pressure and gas sensor.

Uses shared BME68x temperature, humidity and pressure
compensation, with BME688-specific gas measurement.
"""

import time
import struct

from sensors.bme680 import BME680 as BME680Base


def _read24(data):
    value = 0
    for byte in data:
        value = (value << 8) | byte
    return value


class BME688(BME680Base):

    def __init__(self, i2c, address=0x77):
        super().__init__(i2c, address=address)

        # Verify BME688 variant.
        self._variant_id = self._read_byte(0xF0)

        if self._variant_id != 0x01:
            raise RuntimeError(
                "Unexpected BME68x variant: 0x{:02x}".format(
                    self._variant_id
                )
            )

        self._gas_valid = False
        self._heater_stable = False

        print("BME688 variant verified: 0x01")

    def _perform_reading(self):

        elapsed = time.ticks_diff(
            time.ticks_ms(), self._last_reading
        )

        if elapsed < self._min_refresh_time:
            time.sleep_ms(
                self._min_refresh_time - elapsed
            )

        # Configure measurement.
        self._write(
            0x75, [self._filter << 2]
        )

        self._write(
            0x74,
            [
                (self._temp_oversample << 5) |
                (self._pressure_oversample << 2)
            ]
        )

        self._write(
            0x72, [self._humidity_oversample]
        )

        # BME688 high-variant gas measurement enable.
        self._write(0x71, [0x20])

        # Trigger forced-mode measurement.
        ctrl = self._read_byte(0x74)
        ctrl = (ctrl & 0xFC) | 0x01
        self._write(0x74, [ctrl])

        # Wait for new measurement data.
        start = time.ticks_ms()

        while True:
            data = self._read(0x1D, 17)

            if data[0] & 0x80:
                break

            if time.ticks_diff(
                time.ticks_ms(), start
            ) > 3000:
                raise RuntimeError(
                    "BME688 measurement timeout"
                )

            time.sleep_ms(5)

        self._last_reading = time.ticks_ms()

        # Standard temperature, pressure and humidity.
        self._adc_pres = _read24(data[2:5]) / 16
        self._adc_temp = _read24(data[5:8]) / 16

        self._adc_hum = struct.unpack(
            ">H", bytes(data[8:10])
        )[0]

        # BME688-specific gas registers.
        gas_msb = data[15]
        gas_lsb = data[16]

        self._adc_gas = (
            (gas_msb << 2) | (gas_lsb >> 6)
        )

        self._gas_range = gas_lsb & 0x0F

        self._gas_valid = bool(gas_lsb & 0x20)
        self._heater_stable = bool(gas_lsb & 0x10)

        # Temperature compensation.
        var1 = (
            (self._adc_temp / 8) -
            (self._temp_calibration[0] * 2)
        )

        var2 = (
            var1 * self._temp_calibration[1]
        ) / 2048

        var3 = ((var1 / 2) * (var1 / 2)) / 4096

        var3 = (
            var3 * self._temp_calibration[2] * 16
        ) / 16384

        self._t_fine = int(var2 + var3)

    @property
    def gas(self):
        """BME688 gas resistance in ohms."""

        self._perform_reading()

        if not self._gas_valid:
            return None

        var1 = 262144 >> self._gas_range

        var2 = self._adc_gas - 512
        var2 *= 3
        var2 = 4096 + var2

        resistance = (10000 * var1) / var2
        resistance *= 100

        return int(resistance)

    def read(self):

        result = super().read()

        print("BME688 gas diagnostics:")
        print("  ADC:", self._adc_gas)
        print("  Range:", self._gas_range)
        print("  Gas valid:", self._gas_valid)
        print("  Heater stable:", self._heater_stable)
        print("  Resistance:", result["gas_resistance"])

        return result
