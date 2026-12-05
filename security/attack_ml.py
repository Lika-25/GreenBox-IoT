import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import train_test_split
from sklearn.metrics import accuracy_score, classification_report

FEATURE_NAMES = [
    "average_temperature",
    "average_humidity",
    "avg_soil_moisture",
    "avg_light_level",
    "packet_rate",
    "has_valid_token",
]

FEATURE_LABELS = {
    "average_temperature": "Температура (°C)",
    "average_humidity": "Вологість повітря (%)",
    "avg_soil_moisture": "Вологість ґрунту (%)",
    "avg_light_level": "Освітленість (lx)",
    "packet_rate": "Частота пакетів (пак/с)",
    "has_valid_token": "Валідний API-токен (0/1)",
}

CLASS_LABELS = {
    "normal": "Нормальний трафік",
    "spoofing": "Підміна даних (Spoofing)",
    "dos_flood": "DoS-флуд",
    "auth_fail": "Невалідний токен (Auth Fail)",
}

_CACHED_BUNDLE = None

# Генерація датасету IoT-пакетів
def _generate_dataset(samples_per_class: int = 200, seed: int = 777) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    rows = []

    # Normal: стабільні показники, низька частота, валідний токен
    for _ in range(samples_per_class):
        rows.append({
            "average_temperature": round(rng.uniform(18.0, 30.0), 2),
            "average_humidity": round(rng.uniform(40.0, 75.0), 2),
            "avg_soil_moisture": round(rng.uniform(25.0, 70.0), 2),
            "avg_light_level": round(rng.uniform(300.0, 1500.0), 2),
            "packet_rate": round(rng.uniform(0.2, 2.5), 2),
            "has_valid_token": 1,
            "label": "normal",
        })

    # Spoofing: некоректні значення датчиків
    for _ in range(samples_per_class):
        row = {
            "average_temperature": round(rng.uniform(18.0, 30.0), 2),
            "average_humidity": round(rng.uniform(40.0, 75.0), 2),
            "avg_soil_moisture": round(rng.uniform(25.0, 70.0), 2),
            "avg_light_level": round(rng.uniform(300.0, 1500.0), 2),
            "packet_rate": round(rng.uniform(0.5, 5.0), 2),
            "has_valid_token": 1,
            "label": "spoofing",
        }
        # підміна 1-4 датчиків некоректними значеннями
        spoofed_fields = rng.choice(
            ["average_temperature", "average_humidity", "avg_soil_moisture", "avg_light_level"],
            size=int(rng.integers(1, 5)),
            replace=False,
        )
        if "average_temperature" in spoofed_fields:
            row["average_temperature"] = round(rng.choice([rng.uniform(45.0, 999.0), rng.uniform(-80.0, 5.0)]), 2)
        if "average_humidity" in spoofed_fields:
            row["average_humidity"] = round(rng.choice([rng.uniform(-50.0, 15.0), rng.uniform(95.0, 300.0)]), 2)
        if "avg_soil_moisture" in spoofed_fields:
            row["avg_soil_moisture"] = round(rng.choice([rng.uniform(-100.0, 5.0), rng.uniform(95.0, 500.0)]), 2)
        if "avg_light_level" in spoofed_fields:
            row["avg_light_level"] = round(rng.choice([rng.uniform(-500.0, 0.0), rng.uniform(3000.0, 99999.0)]), 2)

        rows.append(row)

    # DoS Flood: велика кількість пакетів за секунду
    for _ in range(samples_per_class):
        rows.append({
            "average_temperature": round(rng.uniform(20.0, 45.0), 2),
            "average_humidity": round(rng.uniform(10.0, 65.0), 2),
            "avg_soil_moisture": round(rng.uniform(5.0, 50.0), 2),
            "avg_light_level": round(rng.uniform(0.0, 1200.0), 2),
            "packet_rate": round(rng.uniform(15.0, 120.0), 2),
            "has_valid_token": 1,
            "label": "dos_flood",
        })

    # Auth Fail: підміна токену
    for _ in range(samples_per_class):
        rows.append({
            "average_temperature": round(rng.uniform(19.0, 29.0), 2),
            "average_humidity": round(rng.uniform(42.0, 72.0), 2),
            "avg_soil_moisture": round(rng.uniform(28.0, 65.0), 2),
            "avg_light_level": round(rng.uniform(400.0, 1400.0), 2),
            "packet_rate": round(rng.uniform(0.5, 6.0), 2),
            "has_valid_token": 0,
            "label": "auth_fail",
        })

    return pd.DataFrame(rows)

# Повертає навчену модель та статистику (з кешуванням у пам'яті)
def get_ml_bundle(force_retrain: bool = False) -> dict:
    global _CACHED_BUNDLE
    if _CACHED_BUNDLE is not None and not force_retrain:
        return _CACHED_BUNDLE

    df = _generate_dataset(samples_per_class=200)
    X = df[FEATURE_NAMES]
    y = df["label"]

    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.25, random_state=777, stratify=y
    )

    model = RandomForestClassifier(n_estimators=100, random_state=777)
    model.fit(X_train, y_train)

    y_pred = model.predict(X_test)
    accuracy = round(float(accuracy_score(y_test, y_pred)) * 100, 2)
    report = classification_report(y_test, y_pred, output_dict=True)

    # важливість ознак за спаданням
    importances = sorted(
        [
            {
                "key": feat,
                "label": FEATURE_LABELS[feat],
                "importance": round(float(imp) * 100, 1),
            }
            for feat, imp in zip(FEATURE_NAMES, model.feature_importances_)
        ],
        key=lambda x: x["importance"],
        reverse=True,
    )

    # розподіл класів
    class_counts = [
        {
            "key": cls,
            "label": CLASS_LABELS[cls],
            "count": int((df["label"] == cls).sum()),
            "f1": round(float(report[cls]["f1-score"]) * 100, 1),
        }
        for cls in CLASS_LABELS
    ]

    _CACHED_BUNDLE = {
        "model": model,
        "accuracy": accuracy,
        "total_samples": len(df),
        "train_samples": len(X_train),
        "test_samples": len(X_test),
        "importances": importances,
        "class_counts": class_counts,
    }
    return _CACHED_BUNDLE

# класифікує один вхідний пакет і повертає результат та ймовірності
def classify_packet(payload: dict) -> dict:
    bundle = get_ml_bundle()
    model = bundle["model"]

    input_df = pd.DataFrame([{
        feat: float(payload.get(feat, 0)) for feat in FEATURE_NAMES
    }])

    predicted_class = model.predict(input_df)[0]
    pb = model.predict_proba(input_df)[0]

    probabilities = sorted(
        [
            {
                "key": cls,
                "label": CLASS_LABELS.get(cls, cls),
                "prob": round(float(p) * 100, 1),
            }
            for cls, p in zip(model.classes_, pb)
        ],
        key=lambda x: x["prob"],
        reverse=True,
    )

    return {
        "predicted_key": predicted_class,
        "predicted_label": CLASS_LABELS.get(predicted_class, predicted_class),
        "confidence": probabilities[0]["prob"],
        "probabilities": probabilities,
    }