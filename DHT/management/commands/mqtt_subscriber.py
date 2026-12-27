import json
import requests
import paho.mqtt.client as mqtt
from django.conf import settings
from django.core.management.base import BaseCommand

class Command(BaseCommand):
    def handle(self, *args, **options):
        # À la connexion : on s'abonne au topic du capteur
        def on_connect(client, userdata, flags, reason_code, properties):
            self.stdout.write(f"MQTT : {reason_code}")
            client.subscribe("sensors/esp8266-001/dht11")

        # À chaque message : on le transmet à ton API existante
        def on_message(client, userdata, msg):
            try:
                data = json.loads(msg.payload)
                r = requests.post("http://127.0.0.1:8000/api/post/", json=data, timeout=60)
                self.stdout.write(f"{data} -> {r.status_code}")
            except (ValueError, requests.RequestException) as e:
                self.stderr.write(str(e))

        client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)
        client.on_connect = on_connect
        client.on_message = on_message
        client.connect(settings.MQTT_HOST, 1883)
        client.loop_forever()   # écoute en continu