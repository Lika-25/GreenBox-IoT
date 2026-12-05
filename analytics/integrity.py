import hashlib
import hmac
import json
import os
from datetime import datetime, timezone
from typing import Tuple

HMAC_SECRET_KEY = os.getenv("GREENBOX_HMAC_KEY", "greenbox-hmac-secret-key").encode("utf-8")
ALLOWED_SOURCES = {"sensor_node", "sensor_node_01", "simulator"}
MAX_CLOCK_SKEW_SECONDS = 300


def _canonical_bytes(payload: dict) -> bytes:
    data_without_sig = {k: v for k, v in payload.items() if k != "hmac"}
    canonical_json = json.dumps(
        data_without_sig,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
    )
    return canonical_json.encode("utf-8")


def sign_sensor_payload(payload: dict, secret_key: bytes = HMAC_SECRET_KEY) -> str:
    return hmac.new(secret_key, _canonical_bytes(payload), hashlib.sha256).hexdigest()


def verify_sensor_payload(payload: dict, secret_key: bytes = HMAC_SECRET_KEY) -> Tuple[bool, str]:
    if not isinstance(payload, dict):
        return False, "Payload має бути JSON-об'єктом"

    source = str(payload.get("source") or payload.get("device_id") or "").strip()
    if not source:
        return False, "Відсутнє поле source або device_id"
    if source not in ALLOWED_SOURCES:
        return False, f"Недовірене джерело '{source}'"

    if "timestamp" in payload and payload["timestamp"] is not None:
        try:
            msg_ts = float(payload["timestamp"])
            now_ts = datetime.now(timezone.utc).timestamp()
            if abs(now_ts - msg_ts) > MAX_CLOCK_SKEW_SECONDS:
                return False, "Повідомлення вийшло за межі допустимого вікна часу"
        except (ValueError, TypeError):
            return False, "Некоректне значення timestamp"

    received_sig = str(payload.get("hmac") or "").strip()
    if not received_sig:
        return False, "Відсутній HMAC-підпис"

    expected_sig = sign_sensor_payload(payload, secret_key=secret_key)
    if not hmac.compare_digest(received_sig, expected_sig):
        return False, "Невідповідність HMAC-підпису (дані змінено або підроблено)"

    return True, "OK"
