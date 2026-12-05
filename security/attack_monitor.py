import json
import time
from collections import defaultdict
from datetime import datetime
import paho.mqtt.client as mqtt
from pymongo import MongoClient


CONFIG = {
    # MQTT-брокер та топіки (підлаштовано під поточну зв'язку команди)
    "broker": "127.0.0.1",
    "port": 1883,
    "topic_telemetry": "greenbox/sensors/data",
    "topic_alerts": "greenbox/security/alerts",

    # Очікуваний токен (якщо None — перевіряємо лише явно підозрілі/фейкові токени)
    "expected_token": None,

    # Допустимі межі показників фітобокса / теплички
    "limits": {
        "temperature": (-5.0, 50.0),      # °C
        "humidity": (5.0, 100.0),         # % вологість повітря
        "soil_moisture": (0.0, 100.0),    # % вологість ґрунту
        "light": (0.0, 20000.0),          # lux освітлення
    },

    # Синоніми назв полів у вхідному JSON
    "field_aliases": {
        "sensor_id": ["sensor_id", "title", "id", "device_id", "node_id"],
        "temperature": ["average_temperature", "temperature", "temp", "t"],
        "humidity": ["average_humidity", "humidity", "air_humidity", "hum"],
        "soil_moisture": ["avg_soil_moisture", "soil_moisture", "soil", "moisture"],
        "light": ["avg_light_level", "light", "lux", "illumination"],
        "token": ["api_token", "token", "auth_token"],
    },

    # Захист від DoS / флуду: скільки повідомлень від одного джерела за вікно секунд
    "flood_max_messages": 8,
    "flood_window_sec": 3.0,

    # Чи зберігати виявлені атаки в MongoDB
    "save_to_mongo": True,
    "mongo_uri": "mongodb://localhost:27017/",
    "mongo_db": "GreenBox_Users_DB",
    "mongo_collection": "cyber_threats",
}

_message_history = defaultdict(list)


def get_mongo_collection():
    if not CONFIG["save_to_mongo"]:
        return None
    client = MongoClient(CONFIG["mongo_uri"], serverSelectionTimeoutMS=2000)
    return client[CONFIG["mongo_db"]][CONFIG["mongo_collection"]]


def extract_field(data: dict, canonical_name: str):
    """Шукає значення поля за списком можливих назв (аліасів)."""
    for alias in CONFIG["field_aliases"].get(canonical_name, [canonical_name]):
        if alias in data:
            return data[alias]
    return None


def check_flood(source_key: str) -> bool:
    now = time.time()
    window = CONFIG["flood_window_sec"]
    recent = [ts for ts in _message_history[source_key] if now - ts <= window]
    recent.append(now)
    _message_history[source_key] = recent
    return len(recent) > CONFIG["flood_max_messages"]


def detect_anomaly(raw_payload: str) -> tuple[bool, str, str, str]:
    """
    Перевіряє вхідне повідомлення.
    Повертає: (is_attack, attack_name, severity, details)
    """
    try:
        payload = json.loads(raw_payload)
    except json.JSONDecodeError:
        return (
            True,
            "Malformed JSON Payload Injection",
            "medium",
            f"Некоректний JSON у потоці телеметрії: {raw_payload[:120]}",
        )

    if not isinstance(payload, dict):
        return (
            True,
            "Invalid Payload Structure",
            "medium",
            "Очікувався JSON-об'єкт, отримано інший тип даних",
        )

    source_key = str(
        payload.get("sensor_id")
        or payload.get("attack_type")
        or payload.get("title")
        or "mqtt_stream"
    )

    # 1. Перевірка DoS / флуду
    if check_flood(source_key):
        return (
            True,
            "MQTT Telemetry DoS Flood",
            "high",
            f"Перевищено ліміт повідомлень ({CONFIG['flood_max_messages']} за {CONFIG['flood_window_sec']}с) від '{source_key}'",
        )

    # 2. Перевірка токена
    token = extract_field(payload, "token")
    if CONFIG["expected_token"] is not None:
        if token != CONFIG["expected_token"]:
            return (
                True,
                "Invalid API Token / Unauthorized Publisher",
                "high",
                f"Невалідний токен від '{source_key}'",
            )
    elif token is not None:
        token_str = str(token).strip().lower()
        if token_str in ("invalid", "bad", "expired", "") or token_str.startswith("fake_token"):
            return (
                True,
                "Unauthorized Access / Fake Token",
                "high",
                f"Виявлено підозрілий токен '{token}' від '{source_key}'",
            )

    # 3. Явний маркер атаки з генератора атак (якщо передається)
    attack_type = payload.get("attack_type")
    if attack_type:
        notes = payload.get("notes") or f"Зафіксовано тип атаки '{attack_type}'"
        return (
            True,
            f"Simulated Attack ({attack_type})",
            "high",
            f"{notes} [джерело: {source_key}]",
        )

    # 4. Перевірка значень за параметрами фітобокса
    for metric, (min_val, max_val) in CONFIG["limits"].items():
        val = extract_field(payload, metric)
        if val is None:
            continue

        if isinstance(val, bool) or not isinstance(val, (int, float)):
            return (
                True,
                "Sensor Data Spoofing (Type Mismatch)",
                "critical",
                f"Невірний тип '{metric}' ({val!r}) від '{source_key}'",
            )

        if not (min_val <= float(val) <= max_val):
            return (
                True,
                f"Anomalous {metric.replace('_', ' ').title()} Value",
                "critical",
                f"Аномальне значення {metric}={val} (допустимо {min_val}..{max_val}) від '{source_key}'",
            )

    return (False, "", "", "")


def save_threat_to_mongo(name: str, severity: str, vector: str, target_node: str):
    col = get_mongo_collection()
    if col is None:
        return
    try:
        count = col.count_documents({})
        doc = {
            "threat_id": f"THR-{count + 1:03d}",
            "name": name,
            "category": "data_integrity",
            "severity": severity,
            "vector": vector,
            "target_node": target_node,
            "status": "active",
            "created_at": datetime.now(),
        }
        col.insert_one(doc)
        print(f"   ↳ Записано в MongoDB ({CONFIG['mongo_collection']}): {doc['threat_id']} [{name}]")
    except Exception as e:
        print(f"   ↳ [WARN] Не вдалося записати в MongoDB: {e}")


def on_connect(client, userdata, flags, reason_code, properties=None):
    print(f"[CONNECTED] Підключено до {CONFIG['broker']}:{CONFIG['port']} (code={reason_code})")
    client.subscribe(CONFIG["topic_telemetry"])
    print(f"[LISTENING] Очікування повідомлень у топіку '{CONFIG['topic_telemetry']}'...")


def on_message(client, userdata, msg):
    raw_text = msg.payload.decode("utf-8", errors="replace")
    is_attack, name, severity, details = detect_anomaly(raw_text)

    if not is_attack:
        print(f"[OK] Нормальна телеметрія: {raw_text}")
        return

    print(f"[ATTACK DETECTED] {name} ({severity}) — {details}")

    alert_payload = {
        "timestamp": datetime.now().isoformat(),
        "threat_name": name,
        "severity": severity,
        "details": details,
        "raw_payload": raw_text,
    }
    client.publish(CONFIG["topic_alerts"], json.dumps(alert_payload, ensure_ascii=False))

    save_threat_to_mongo(
        name=name,
        severity=severity,
        vector=details,
        target_node="MQTT Telemetry Stream",
    )


def main():
    client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)
    client.on_connect = on_connect
    client.on_message = on_message

    client.connect(CONFIG["broker"], CONFIG["port"], keepalive=60)
    client.loop_forever()


if __name__ == "__main__":
    main()