import json
import sys
import paho.mqtt.client as mqtt
from datetime import datetime, timezone
from analytics.integrity import sign_sensor_payload

MQTT_BROKER = "localhost"
MQTT_PORT = 1883
MQTT_SENSORS_TOPIC = "greenbox/sensors/data"

SCENARIOS = {
    "good": {
        "title": "Нормальний стан фітобокса",
        "average_temperature": 23.5,
        "average_humidity": 62.0,
        "avg_soil_moisture": 45.0,
        "avg_light_level": 1100.0,
        "notes": "Усі показники в нормі",
    },
    "warning": {
        "title": "Попередження: підвищена температура / сухіший ґрунт",
        "average_temperature": 28.0,
        "average_humidity": 52.0,
        "avg_soil_moisture": 26.0,
        "avg_light_level": 900.0,
        "notes": "Потребує уваги",
    },
    "danger": {
        "title": "Критичний стан: перегрів або пересушений ґрунт",
        "average_temperature": 32.5,
        "average_humidity": 40.0,
        "avg_soil_moisture": 15.0,
        "avg_light_level": 1400.0,
        "notes": "Критичне відхилення показників",
    },
}


def send_scenario(scenario_name: str = "good"):
    payload = SCENARIOS.get(scenario_name, SCENARIOS["good"])
    payload["source"] = "sensor_node"
    payload["timestamp"] = datetime.now(timezone.utc).timestamp()
    payload["hmac"] = sign_sensor_payload(payload)

    client = mqtt.Client()
    client.connect("127.0.0.1", MQTT_PORT, keepalive=60)
    client.loop_start()
    info = client.publish(MQTT_SENSORS_TOPIC, json.dumps(payload, ensure_ascii=False))
    info.wait_for_publish(timeout=5)
    client.loop_stop()
    client.disconnect()


if __name__ == "__main__":
    selected = sys.argv[1] if len(sys.argv) > 1 else "good"
    send_scenario(selected)
