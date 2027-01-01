import time
import machine
import dht


class DHT22:

    def __init__(self, pin=4):
        self.pin = pin
        self.sensor = dht.DHT22(machine.Pin(pin))

    def start(self):
        """No initialization command required."""
        pass

    def stop(self):
        """No stop command required."""
        pass

    def read(self):
        """Return temperature and humidity."""

        try:
            self.sensor.measure()

            temperature = self.sensor.temperature()
            humidity = self.sensor.humidity()

            return {
                "temperature": temperature,
                "humidity": humidity
            }

        except OSError as e:
            print("DHT22 read error:", e)
            return None