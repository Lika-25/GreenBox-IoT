import ssl
import time
from pathlib import Path
import paho.mqtt.client as mqtt

BROKER = "127.0.0.1"
PORT_PLAIN = 1883
PORT_TLS = 8883

BASE_DIR = Path(__file__).resolve().parent.parent
CERTS_DIR = BASE_DIR / "mosquitto" / "certs"


def _make_client(client_id: str, username: str | None = None, password: str | None = None):
    client = mqtt.Client(
        callback_api_version=mqtt.CallbackAPIVersion.VERSION2,
        client_id=client_id,
        protocol=mqtt.MQTTv5,
    )
    if username and password:
        client.username_pw_set(username, password)
    return client


def test_1_anonymous_and_bad_credentials():
    print("\n=== ТЕСТ 1: Підключення без логіна та пароля ===")
    result = {"reason": None}

    def on_connect(client, userdata, flags, reason_code, properties):
        result["reason"] = str(reason_code)
        client.disconnect()

    client = _make_client("anon_attacker")
    client.on_connect = on_connect
    try:
        client.connect(BROKER, PORT_PLAIN, keepalive=10)
        client.loop_start()
        time.sleep(1.5)
        client.loop_stop()
        print(f"Результат брокера: {result['reason']}")
    except Exception as e:
        print(f"Помилка з'єднання: {type(e).__name__}: {e}")


def test_1b_invalid_tls_certificate():
    print("\n=== ТЕСТ 2: Підключення до TLS (порт 8883) без валідного сертифіката ===")
    
    client = _make_client("untrusted_tls_client", "sensor_node", "sensor123")
    
    # Вмикаємо стандартну перевірку TLS без CA-сертифіката
    
    client.tls_set(cert_reqs=ssl.CERT_REQUIRED)
    try:
        client.connect(BROKER, PORT_TLS, keepalive=10)
        print("УВАГА: Підключення вдалося (перевірте налаштування TLS на брокері).")
        client.disconnect()
    except (ssl.SSLError, ConnectionRefusedError, OSError) as e:
        print(f"Відмова: {type(e).__name__}: {e}")


def test_2_acl_violation():
    print("\n=== ТЕСТ 3: Порушення правил ACL (sensor_node та чужі топіки) ===")
    events = []

    def on_connect(client, userdata, flags, reason_code, properties):
        print(f"[CONNECT] sensor_node підключився: {reason_code}")
        # Дозволена публікація
        info_ok = client.publish("greenbox/sensors/data", '{"temp": 24.0}', qos=1)
        # Заборонена публікація в адмінський топік
        info_deny = client.publish("greenbox/admin/override", '{"pump": "ON_MAX"}', qos=1)
        # Заборонена підписка на чужий топік
        client.subscribe("greenbox/security/#", qos=1)
        events.append(("pub_ok_mid", info_ok.mid))
        events.append(("pub_deny_mid", info_deny.mid))

    def on_publish(client, userdata, mid, reason_code, properties):
        print(f"[PUBLISH mid={mid}] Відповідь брокера: {reason_code}")

    def on_subscribe(client, userdata, mid, reason_code_list, properties):
        codes = [str(rc) for rc in reason_code_list]
        print(f"[SUBSCRIBE greenbox/security/#] Відповідь брокера: {codes}")

    client = _make_client("sensor_acl_test", "sensor_node", "sensor123")
    client.on_connect = on_connect
    client.on_publish = on_publish
    client.on_subscribe = on_subscribe

    try:
        client.connect(BROKER, PORT_PLAIN, keepalive=15)
        client.loop_start()
        time.sleep(2.5)
        client.loop_stop()
        client.disconnect()
    except Exception as e:
        print(f"Помилка з'єднання: {type(e).__name__}: {e}")


if __name__ == "__main__":
    print(f"Запуск тестів контролю доступу до {BROKER}...")
    test_1_anonymous_and_bad_credentials()
    test_1b_invalid_tls_certificate()
    test_2_acl_violation()
    print("\nТестування завершено.")