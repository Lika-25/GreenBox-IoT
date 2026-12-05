import json

try:
    from .integrity import verify_sensor_payload
except ImportError:
    from integrity import verify_sensor_payload
    
from datetime import datetime
import paho.mqtt.client as mqtt
import pymongo

MQTT_BROKER = "127.0.0.1"
MQTT_PORT = 1883
MQTT_SENSORS_TOPIC = "greenbox/sensors/data"

MONGO_HOST = "localhost"
MONGO_PORT = 27017
MONGO_DB = "GreenBox_Analytics_DB"
MONGO_COLLECTION = "analytics_reports"

FIELD_TITLE = "title"
FIELD_TEMP = "average_temperature"
FIELD_HUMIDITY = "average_humidity"
FIELD_SOIL = "avg_soil_moisture"
FIELD_LIGHT = "avg_light_level"
FIELD_NOTES = "notes"

TEMP_WARNING = 25.0
TEMP_DANGER = 30.0
SOIL_WARNING = 35.0
SOIL_DANGER = 20.0

mongo_client = pymongo.MongoClient(MONGO_HOST, MONGO_PORT)
db = mongo_client[MONGO_DB]
reports_collection = db[MONGO_COLLECTION]


def calculate_health_status(temperature: float, soil_moisture: float) -> str:
    
    if temperature > TEMP_DANGER or soil_moisture < SOIL_DANGER:
        return "danger"
    elif (TEMP_WARNING < temperature <= TEMP_DANGER) or (SOIL_DANGER <= soil_moisture < SOIL_WARNING):
        return "warning"
    return "good"


def on_connect(client, userdata, flags, rc):
    if rc == 0:
        print(f"[MQTT] Підключено до {MQTT_BROKER}:{MQTT_PORT}")
        client.subscribe(MQTT_SENSORS_TOPIC)
        print(f"[MQTT] Слухаємо топік: {MQTT_SENSORS_TOPIC}")
    else:
        print(f"[MQTT] Помилка підключення, код: {rc}")


def on_message(client, userdata, msg):
    try:
        raw_payload = msg.payload.decode("utf-8")
        data = json.loads(raw_payload)

        is_valid, reason = verify_sensor_payload(data)
        if not is_valid:
            print(f"[REJECTED] Повідомлення відхилено: {reason}")
            return

        temperature = float(data.get(FIELD_TEMP, 0))
        humidity = float(data.get(FIELD_HUMIDITY, 0))
        soil_moisture = float(data.get(FIELD_SOIL, 0))
        light_level = float(data.get(FIELD_LIGHT, 0))
        title = data.get(FIELD_TITLE) or f"MQTT звіт {datetime.now().strftime('%H:%M:%S')}"
        notes = data.get(FIELD_NOTES, "Дані отримано через MQTT")

        status = calculate_health_status(temperature, soil_moisture)

        report_doc = {
            "title": title,
            "created_at": datetime.now(),
            "average_temperature": temperature,
            "average_humidity": humidity,
            "avg_soil_moisture": soil_moisture,
            "avg_light_level": light_level,
            "plant_health_status": status,
            "notes": notes,
            "source": "mqtt",
        }

        inserted = reports_collection.insert_one(report_doc)
        print(
            f"[OK] Звіт збережено (id={inserted.inserted_id}) | "
            f"T={temperature}°C, Ґрунт={soil_moisture}% -> статус: {status}"
        )

    except json.JSONDecodeError:
        print("[ПОМИЛКА] Некоректний JSON у повідомленні:", msg.payload)
    except (ValueError, TypeError) as e:
        print("[ПОМИЛКА] Невірний тип даних у полях датчиків:", e)
    except Exception as e:
        print("[ПОМИЛКА] Збій при обробці повідомлення:", e)


def main():
    client = mqtt.Client()
    client.on_connect = on_connect
    client.on_message = on_message

    client.connect(MQTT_BROKER, MQTT_PORT, keepalive=60)
    print("Сервіс обробки даних датчиків запущено. Натисніть Ctrl+C для виходу.")
    client.loop_forever()


if __name__ == "__main__":
    main()
