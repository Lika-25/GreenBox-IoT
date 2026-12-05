import json
import time
import random
from datetime import datetime
import paho.mqtt.client as mqtt
from typing import Dict, List

BROKER = "127.0.0.1"
PORT = 1883
TOPIC = "greenbox/sensors/data"

def _publish_packets(packets: List[Dict], delay: float = 0.0) -> List[str]:
    logs = []
    client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)
    try:
        client.connect(BROKER, PORT, keepalive=60)
        client.loop_start()
        for pkt in packets:
            payload_str = json.dumps(pkt, ensure_ascii=False)
            info = client.publish(TOPIC, payload_str)
            info.wait_for_publish(timeout=5)
            ts = datetime.now().strftime("%H:%M:%S")
            logs.append(f"[{ts}] 📤 MQTT -> {TOPIC} | {payload_str}")
            if delay > 0:
                time.sleep(delay)
        client.loop_stop()
        client.disconnect()
    except Exception as e:
        logs.append(f"[ERROR] Не вдалося підключитися до {BROKER}:{PORT} ({e})")
    return logs

def run_attack(profile: str, threat_name: str, is_neutralized: bool = False) -> dict:
    ts = datetime.now().strftime("%H:%M:%S")
    mode = "Перевірка (захищено)" if is_neutralized else "Відкритий (без захисту)"
    logs = [f"[{ts}] ⚡ Старт: {threat_name} | Профіль: {profile} | Режим: {mode}"]

    if profile == "spoofing":
        packets = [{
            "title": "[ATTACK] Sensor Data Spoofing",
            "average_temperature": round(random.uniform(150.0, 999.9), 2),
            "average_humidity": round(random.uniform(-50.0, -10.0), 2),
            "avg_soil_moisture": round(random.uniform(-100.0, -5.0), 2),
            "avg_light_level": round(random.uniform(50000.0, 99999.0), 2),
            "notes": "Аномальна ін'єкція показників датчиків",
            "attack_type": "spoofing",
            "timestamp": datetime.now().isoformat(),
        }]
        logs.extend(_publish_packets(packets))

    elif profile == "auth_fail":
        fake_token = f"fake_token_{random.randint(1000, 9999)}"
        packets = [{
            "title": "[ATTACK] Unauthorized Access Attempt",
            "average_temperature": 24.5,
            "average_humidity": 58.0,
            "avg_soil_moisture": 42.0,
            "avg_light_level": 1050.0,
            "notes": f"Спроба відправки з невалідним токеном: {fake_token}",
            "api_token": fake_token,
            "attack_type": "auth_fail",
            "timestamp": datetime.now().isoformat(),
        }]
        logs.extend(_publish_packets(packets))

    elif profile == "dos":
        packets = [
            {
                "title": f"[ATTACK] DoS Flood #{i}",
                "average_temperature": round(random.uniform(35.0, 45.0), 2),
                "average_humidity": 10.0,
                "avg_soil_moisture": 5.0,
                "avg_light_level": 0.0,
                "notes": f"Масована розсилка пакетів (пакет {i}/10)",
                "attack_type": "dos_flood",
                "seq": i,
                "timestamp": datetime.now().isoformat(),
            }
            for i in range(1, 11)
        ]
        logs.extend(_publish_packets(packets, delay=0.05))

    else:
        return {"status": "error", "logs": [f"[{ts}] ⚠️ Для цієї загрози не налаштовано профіль симуляції."]}

    logs.append(f"[{datetime.now().strftime('%H:%M:%S')}] ✅ Симуляцію завершено.")
    return {"status": "ok", "logs": logs}
