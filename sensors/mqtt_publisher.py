import json
import random
import time
from datetime import datetime
import paho.mqtt.client as mqtt
import pymongo
import os

MQTT_BROKER = os.getenv("MQTT_BROKER", "127.0.0.1")
MQTT_PORT = 1883
MQTT_TOPIC = "greenbox/sensors/data"
PUBLISH_INTERVAL = 5 

MONGO_HOST = "localhost"
MONGO_PORT = 27017
MONGO_DB = "GreenBox_Sensors_DB"
MONGO_COLLECTION = "sensors"


def get_active_sensors() -> list[str]:
    """Отримує список назв активних датчиків із MongoDB."""
    try:
        client = pymongo.MongoClient(MONGO_HOST, MONGO_PORT, serverSelectionTimeoutMS=2000)
        db = client[MONGO_DB]
        sensors = db[MONGO_COLLECTION].find({"is_active": True})
        names = [s.get("name", "Sensor") for s in sensors]
        client.close()
        return names
    except Exception as e:
        print(f"[WARN] Не вдалося прочитати датчики з MongoDB ({e}). Використовуються стандартні.")
        return []


def generate_payload(active_sensors: list[str]) -> dict:
    """Генерує телеметрію у форматі JSON, сумісному з analytics/mqtt_listener.py."""
    temperature = round(random.uniform(20.0, 33.0), 1)
    humidity = round(random.uniform(40.0, 75.0), 1)
    soil_moisture = round(random.uniform(15.0, 60.0), 1)
    light_level = round(random.uniform(700.0, 1500.0), 1)

    sensors_info = ", ".join(active_sensors) if active_sensors else "DHT22, SoilMoisture, BH1750"

    return {
        "title": f"Телеметрія датчиків ({datetime.now().strftime('%H:%M:%S')})",
        "average_temperature": temperature,
        "average_humidity": humidity,
        "avg_soil_moisture": soil_moisture,
        "avg_light_level": light_level,
        "notes": f"Активні датчики: {sensors_info}",
    }


def main():
    #client = mqtt.Client() ВНИМАНИЕ замена и удалить листенер
    client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)
    try:
        client.connect(MQTT_BROKER, MQTT_PORT, keepalive=60)
    except Exception as e:
        print(f"[ПОМИЛКА] Не вдалося підключитися до брокера {MQTT_BROKER}:{MQTT_PORT} -> {e}")
        return

    client.loop_start()
    print(f"[MQTT] Publisher датчиків запущено -> {MQTT_BROKER}:{MQTT_PORT} | топік: {MQTT_TOPIC}")
    print("Натисніть Ctrl+C для зупинки.\n")

    try:
        while True:
            active_sensors = get_active_sensors()
            payload = generate_payload(active_sensors)
            message = json.dumps(payload, ensure_ascii=False)

            info = client.publish(MQTT_TOPIC, message)
            info.wait_for_publish(timeout=5)

            print(
                f"[SENT] T={payload['average_temperature']}°C | "
                f"H={payload['average_humidity']}% | "
                f"Ґрунт={payload['avg_soil_moisture']}% | "
                f"Світло={payload['avg_light_level']} lx"
            )
            time.sleep(PUBLISH_INTERVAL)
    except KeyboardInterrupt:
        print("\n[MQTT] Зупинка publisher...")
    finally:
        client.loop_stop()
        client.disconnect()


if __name__ == "__main__":
    main()