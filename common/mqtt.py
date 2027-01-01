
from umqtt.simple import MQTTClient
import sys

MQTT_BROKER = "10.0.0.71"
MQTT_PORT = 1883


class MqttSend:

    def __init__(self, client=b"esp32", broker=MQTT_BROKER, port=MQTT_PORT):
        self.client = None
        self.connected = False

        print("Connecting to MQTT...")

        try:
            self.client = MQTTClient(
                client_id=client,
                server=broker,
                port=port,
                keepalive=120
            )

            self.client.connect()
            self.connected = True
            print("MQTT connected")

        except Exception as e:
            print("MQTT connection failed:", repr(e))
            self.client = None
            self.connected = False

    def sendmsg(self, message, topic):
        if not self.connected or self.client is None:
            print("MQTT not connected")
            return False

        try:
            self.client.publish(topic, message)
            print("Message published: ", topic)
            return True

        except Exception as e:
            print("MQTT publish failed:", repr(e))
            sys.print_exception(e)
            raise

    def close(self):
        if self.client is not None:
            try:
                self.client.disconnect()
            except Exception as e:
                print("MQTT disconnect error:", repr(e))

            self.client = None
            self.connected = False

