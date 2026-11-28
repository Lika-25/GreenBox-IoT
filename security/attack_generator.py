import json
import time
import random
from datetime import datetime
import paho.mqtt.client as mqtt

BROKER = "broker.hivemq.com"
PORT = 1883
TOPIC = "greenbox/sensors/data"

def _publish_packets(packets: list[dict], delay: float = 0.0) -> list[str]:
    logs = []
    client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)
    try:
        client.connect(BROKER, PORT, 60)
        for pkt in packets:
            payload_str = json.dumps(pkt, ensure_ascii=False)
            client.publish(TOPIC, payload_str)
            ts = datetime.now().strftime("%H:%M:%S")
            logs.append(f"[{ts}] 📤 MQTT -> {TOPIC} | {payload_str}")
            if delay > 0:
                time.sleep(delay)
        client.disconnect()
    except Exception as e:
        logs.append(f"[ERROR] Не вдалося підключитися до {BROKER}:{PORT} ({e})")
    return logs

def run_attack(profile: str, threat_name: str, is_neutralized: bool = False) -> dict:
    ts = datetime.now().strftime("%H:%M:%S")
    mode = "Перевірка (захищено)" if is_neutralized else "Видкритий (без захисту)"
    logs = [f"[{ts}] ⚡ Старт: {threat_name} | Профіль: {profile} | Режим: {mode}"]

    if profile == "spoofing":
        packets = [{
            "sensor_id": "esp32_main",
            "temperature": round(random.uniform(150.0, 999.9), 2),
            "humidity": round(random.uniform(-50.0, -10.0), 2),
            "attack_type": "spoofing",
            "timestamp": datetime.now().isoformat()
        }]
        logs.extend(_publish_packets(packets))

    elif profile == "auth_fail":
        packets = [{
            "sensor_id": "unknown_device",
            "api_token": f"fake_token_{random.randint(1000, 9999)}",
            "attack_type": "auth_fail",
            "timestamp": datetime.now().isoformat()
        }]
        logs.extend(_publish_packets(packets))

    elif profile == "dos":
        packets = [
            {
                "sensor_id": "botnet_node",
                "seq": i,
                "attack_type": "dos_flood",
                "timestamp": datetime.now().isoformat()
            }
            for i in range(1, 11)
        ]
        logs.extend(_publish_packets(packets, delay=0.05))

    else:
        return {"status": "error", "logs": [f"[{ts}] ⚠️ Для цієї загрози не налаштовано профіль симуляції."]}

    logs.append(f"[{datetime.now().strftime('%H:%M:%S')}] ✅ Симуляцію завершено.")
    return {"status": "ok", "logs": logs}