from datetime import datetime, timedelta
import numpy as np
import pandas as pd
from pymongo import MongoClient
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import accuracy_score
from sklearn.model_selection import train_test_split

MONGO_URI = "mongodb://localhost:27017/"
SENSORS_DB = "GreenBox_Sensors_DB"


def _load_base_sensors():
    """Беремо датчики з MongoDB, якщо база доступна, інакше — базовий список."""
    default_sensors = [
        {"name": "DHT22", "sensor_type": "Температура / Вологість", "pin": "GPIO 4", "is_active": True},
        {"name": "YL-69", "sensor_type": "Вологість ґрунту", "pin": "GPIO 17", "is_active": True},
        {"name": "BH1750", "sensor_type": "Освітленість", "pin": "I2C", "is_active": True},
        {"name": "MQ-135", "sensor_type": "Якість повітря (CO2)", "pin": "GPIO 27", "is_active": True},
    ]
    try:
        client = MongoClient(MONGO_URI, serverSelectionTimeoutMS=1500)
        docs = list(client[SENSORS_DB]["sensors"].find({}, {"_id": 0}))
        return docs if docs else default_sensors
    except Exception:
        return default_sensors


def _build_sensors_dataframe():
    """Формує DataFrame телеметрії датчиків із нормальними та аномальними показниками."""
    sensors = _load_base_sensors()
    now = datetime.now()
    rng = np.random.default_rng(42)
    rows = []

    for idx in range(80):
        s = sensors[idx % len(sensors)]
        sensor_name = str(s.get("name", "Sensor"))
        sensor_type = str(s.get("sensor_type", "Універсальний"))

        # Частина вимірювань — аномальні (перегрів, пересушення або збій датчика)
        is_anomaly = (idx % 6 == 0)

        if is_anomaly:
            temp = round(float(rng.uniform(31.5, 42.0)), 1)
            humidity = round(float(rng.uniform(15.0, 32.0)), 1)
            soil = round(float(rng.uniform(5.0, 18.0)), 1)
            light = round(float(rng.uniform(1600.0, 2400.0)), 1)
        else:
            temp = round(float(rng.uniform(20.5, 27.5)), 1)
            humidity = round(float(rng.uniform(48.0, 72.0)), 1)
            soil = round(float(rng.uniform(35.0, 65.0)), 1)
            light = round(float(rng.uniform(800.0, 1350.0)), 1)

        rows.append({
            "timestamp": (now - timedelta(minutes=(80 - idx) * 10)).strftime("%Y-%m-%d %H:%M"),
            "sensor_name": sensor_name,
            "sensor_type": sensor_type,
            "temperature": temp,
            "humidity": humidity,
            "soil_moisture": soil,
            "light_level": light,
            "status": "anomaly" if is_anomaly else "normal",
        })

    return pd.DataFrame(rows)


def get_sensor_ml_dashboard_data():
    df = _build_sensors_dataframe()

    # Статистика через pandas та numpy
    total_readings = int(len(df))
    anomaly_count = int((df["status"] == "anomaly").sum())
    normal_count = int(total_readings - anomaly_count)

    temp_array = df["temperature"].to_numpy(dtype=float)
    avg_temp = round(float(np.mean(temp_array)), 1)
    max_temp = round(float(np.max(temp_array)), 1)

    # Групування по датчиках через pandas
    sensor_stats_df = (
        df.groupby("sensor_name", as_index=False)
        .agg(
            readings_count=("timestamp", "count"),
            avg_temp=("temperature", "mean"),
            avg_soil=("soil_moisture", "mean"),
            anomalies=("status", lambda s: int((s == "anomaly").sum())),
        )
        .sort_values(by="readings_count", ascending=False)
    )
    sensor_stats_df["avg_temp"] = sensor_stats_df["avg_temp"].round(1)
    sensor_stats_df["avg_soil"] = sensor_stats_df["avg_soil"].round(1)
    sensor_stats = sensor_stats_df.to_dict(orient="records")

    # Навчання моделі Scikit-learn (RandomForestClassifier) для виявлення аномалій датчиків
    features = df[["temperature", "humidity", "soil_moisture", "light_level"]].to_numpy()
    labels = (df["status"] == "anomaly").astype(int).to_numpy()

    X_train, X_test, y_train, y_test = train_test_split(
        features, labels, test_size=0.25, random_state=42, stratify=labels
    )

    model = RandomForestClassifier(n_estimators=50, random_state=42)
    model.fit(X_train, y_train)

    y_pred = model.predict(X_test)
    model_accuracy = round(float(accuracy_score(y_test, y_pred)) * 100, 1)

    # Прогноз моделі для кожного рядка
    df["ml_prediction"] = np.where(model.predict(features) == 1, "Аномалія", "Норма")
    recent_readings = df.tail(15).iloc[::-1].to_dict(orient="records")

    return {
        "total_readings": total_readings,
        "normal_count": normal_count,
        "anomaly_count": anomaly_count,
        "avg_temp": avg_temp,
        "max_temp": max_temp,
        "model_accuracy": model_accuracy,
        "sensor_stats": sensor_stats,
        "recent_readings": recent_readings,
    }
