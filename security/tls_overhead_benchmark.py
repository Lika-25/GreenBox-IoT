import asyncio
import datetime
import json
import ssl
import tempfile
import threading
import time
from pathlib import Path

import paho.mqtt.client as mqtt
from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import rsa
from cryptography.x509.oid import NameOID

HOST = "127.0.0.1"
PLAIN_PORT = 1883
TLS_PORT = 8883
TOPIC = "greenbox/sensors/data"
MESSAGES_COUNT = 50

PAYLOAD = {
    "title": "Телеметрія датчиків (Lab 5 Benchmark)",
    "average_temperature": 24.5,
    "average_humidity": 60.2,
    "avg_soil_moisture": 44.0,
    "avg_light_level": 1120.0,
    "api_token": "greenbox_secret_token_2026",
    "notes": "Активні датчики: DHT22, YL-69, BH1750",
}


def generate_self_signed_cert(cert_dir: Path) -> tuple[Path, Path]:
    """Генерує тимчасовий TLS-сертифікат та ключ для локального тесту."""
    key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    subject = issuer = x509.Name([
        x509.NameAttribute(NameOID.COMMON_NAME, "localhost"),
        x509.NameAttribute(NameOID.ORGANIZATION_NAME, "GreenBox-IoT"),
    ])
    now = datetime.datetime.now(datetime.timezone.utc)
    cert = (
        x509.CertificateBuilder()
        .subject_name(subject)
        .issuer_name(issuer)
        .public_key(key.public_key())
        .serial_number(x509.random_serial_number())
        .not_valid_before(now - datetime.timedelta(minutes=5))
        .not_valid_after(now + datetime.timedelta(days=1))
        .add_extension(
            x509.SubjectAlternativeName([x509.DNSName("localhost"), x509.IPAddress(__import__("ipaddress").IPv4Address("127.0.0.1"))]),
            critical=False,
        )
        .sign(key, hashes.SHA256())
    )

    cert_path = cert_dir / "server.crt"
    key_path = cert_dir / "server.key"
    cert_path.write_bytes(cert.public_bytes(serialization.Encoding.PEM))
    key_path.write_bytes(
        key.private_bytes(
            serialization.Encoding.PEM,
            serialization.PrivateFormat.TraditionalOpenSSL,
            serialization.NoEncryption(),
        )
    )
    return cert_path, key_path


class ByteCountingBroker:
    """Мінімальний MQTT-брокер (TCP / TLS), який підраховує прийняті байти."""

    def __init__(self, port: int, ssl_ctx: ssl.SSLContext | None = None):
        self.port = port
        self.ssl_ctx = ssl_ctx
        self.received_app_bytes = 0
        self.publish_packets = 0

    async def handle_client(self, reader: asyncio.StreamReader, writer: asyncio.StreamWriter):
        try:
            while True:
                header = await reader.readexactly(1)
                multiplier, rem_len = 1, 0
                len_bytes = 0
                while True:
                    b = (await reader.readexactly(1))[0]
                    len_bytes += 1
                    rem_len += (b & 127) * multiplier
                    if (b & 128) == 0:
                        break
                    multiplier *= 128

                payload = await reader.readexactly(rem_len) if rem_len > 0 else b""
                pkt_type = header[0] & 0xF0

                if pkt_type == 0x10:  # CONNECT
                    writer.write(b"\x20\x02\x00\x00")
                    await writer.drain()
                elif pkt_type == 0x30:  # PUBLISH
                    self.publish_packets += 1
                    self.received_app_bytes += 1 + len_bytes + rem_len
                    qos = (header[0] & 0x06) >> 1
                    if qos == 1:
                        t_len = int.from_bytes(payload[0:2], "big")
                        pkt_id = payload[2 + t_len : 4 + t_len]
                        writer.write(b"\x40\x02" + pkt_id)
                        await writer.drain()
                elif pkt_type == 0xC0:  # PINGREQ
                    writer.write(b"\xD0\x00")
                    await writer.drain()
                elif pkt_type == 0xE0:  # DISCONNECT
                    break
        except (asyncio.IncompleteReadError, ConnectionResetError):
            pass
        finally:
            writer.close()

    async def start(self):
        return await asyncio.start_server(self.handle_client, HOST, self.port, ssl=self.ssl_ctx)


def run_benchmark(port: int, use_tls: bool, ca_cert: Path | None = None) -> dict:
    client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)
    if use_tls and ca_cert:
        client.tls_set(ca_certs=str(ca_cert))
        client.tls_insecure_set(True)

    # 1. Замір часу підключення (+ TLS Handshake)
    t_conn_start = time.perf_counter()
    client.connect(HOST, port, keepalive=60)
    client.loop_start()
    conn_ms = (time.perf_counter() - t_conn_start) * 1000

    message = json.dumps(PAYLOAD, ensure_ascii=False)
    latencies = []

    # 2. Замір затримки публікації (QoS 1 для точного підтвердження PUBACK)
    for _ in range(MESSAGES_COUNT):
        t0 = time.perf_counter()
        info = client.publish(TOPIC, message, qos=1)
        info.wait_for_publish(timeout=5)
        latencies.append((time.perf_counter() - t0) * 1000)

    client.loop_stop()
    client.disconnect()

    raw_mqtt_size = len(TOPIC.encode("utf-8")) + len(message.encode("utf-8")) + 6
    # TLS 1.2/1.3 додає заголовок запису (5 Б) + MAC/AEAD тег (16 Б) + padding/IV (~8-16 Б)
    estimated_wire_size = raw_mqtt_size + (29 if use_tls else 0)

    return {
        "connect_ms": round(conn_ms, 2),
        "avg_latency_ms": round(sum(latencies) / len(latencies), 3),
        "max_latency_ms": round(max(latencies), 3),
        "packet_size_bytes": estimated_wire_size,
        "payload_bytes": len(message.encode("utf-8")),
    }


def main():
    with tempfile.TemporaryDirectory() as tmp:
        cert_path, key_path = generate_self_signed_cert(Path(tmp))

        ssl_ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
        ssl_ctx.load_cert_chain(certfile=str(cert_path), keyfile=str(key_path))

        plain_broker = ByteCountingBroker(PLAIN_PORT, ssl_ctx=None)
        tls_broker = ByteCountingBroker(TLS_PORT, ssl_ctx=ssl_ctx)

        loop = asyncio.new_event_loop()

        def start_brokers():
            asyncio.set_event_loop(loop)
            loop.run_until_complete(asyncio.gather(plain_broker.start(), tls_broker.start()))
            loop.run_forever()

        thread = threading.Thread(target=start_brokers, daemon=True)
        thread.start()
        time.sleep(0.5)

        print(f"=== Запуск бенчмарку ({MESSAGES_COUNT} повідомлень, payload={len(json.dumps(PAYLOAD, ensure_ascii=False).encode())} байт) ===\n")

        plain_res = run_benchmark(PLAIN_PORT, use_tls=False)
        tls_res = run_benchmark(TLS_PORT, use_tls=True, ca_cert=cert_path)

        conn_overhead_pct = round(((tls_res["connect_ms"] - plain_res["connect_ms"]) / max(plain_res["connect_ms"], 0.01)) * 100, 1)
        lat_overhead_pct = round(((tls_res["avg_latency_ms"] - plain_res["avg_latency_ms"]) / max(plain_res["avg_latency_ms"], 0.001)) * 100, 1)
        size_overhead_bytes = tls_res["packet_size_bytes"] - plain_res["packet_size_bytes"]
        size_overhead_pct = round((size_overhead_bytes / plain_res["packet_size_bytes"]) * 100, 1)

        print(f"{'Метрика':<32} | {'MQTT (1883)':<14} | {'MQTTS/TLS (8883)':<16} | {'Різниця (Overhead)'}")
        print("-" * 88)
        print(f"{'Час підключення (мс)':<32} | {plain_res['connect_ms']:<14} | {tls_res['connect_ms']:<16} | +{round(tls_res['connect_ms'] - plain_res['connect_ms'], 2)} мс ({conn_overhead_pct}%)")
        print(f"{'Сер. затримка публікації (мс)':<32} | {plain_res['avg_latency_ms']:<14} | {tls_res['avg_latency_ms']:<16} | +{round(tls_res['avg_latency_ms'] - plain_res['avg_latency_ms'], 3)} мс ({lat_overhead_pct}%)")
        print(f"{'Макс. затримка (мс)':<32} | {plain_res['max_latency_ms']:<14} | {tls_res['max_latency_ms']:<16} | -")
        print(f"{'Розмір пакета (байт)':<32} | {plain_res['packet_size_bytes']:<14} | {tls_res['packet_size_bytes']:<16} | +{size_overhead_bytes} байт (+{size_overhead_pct}%)")

        loop.call_soon_threadsafe(loop.stop)


if __name__ == "__main__":
    main()
