from datetime import datetime, timedelta
import os
import numpy as np
import pandas as pd
import pymongo
from sklearn.linear_model import Ridge
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

MONGO_HOST = "localhost"
MONGO_PORT = 27017
MONGO_URI = os.environ.get("MONGO_URI")
MONGO_DB = "GreenBox_Analytics_DB"
MONGO_COLLECTION = "analytics_reports"

METRICS = [
    "average_temperature",
    "average_humidity",
    "avg_soil_moisture",
    "avg_light_level",
]

DEFAULT_BASELINES = {
    "average_temperature": 23.5,
    "average_humidity": 60.0,
    "avg_soil_moisture": 42.0,
    "avg_light_level": 900.0,
}


def calculate_predicted_status(temperature: float, soil_moisture: float) -> str:
    if temperature > 30.0 or soil_moisture < 20.0:
        return "danger"
    if (25.0 < temperature <= 30.0) or (20.0 <= soil_moisture < 35.0):
        return "warning"
    return "good"


def load_history_dataframe(limit: int = 200) -> pd.DataFrame:
    if MONGO_URI and MONGO_URI.strip():
        client = pymongo.MongoClient(MONGO_URI.strip())
    else:
        client = pymongo.MongoClient(MONGO_HOST, MONGO_PORT)

    collection = client[MONGO_DB][MONGO_COLLECTION]

    docs = list(
        collection.find(
            {},
            {
                "_id": 0,
                "created_at": 1,
                "average_temperature": 1,
                "average_humidity": 1,
                "avg_soil_moisture": 1,
                "avg_light_level": 1,
                "plant_health_status": 1,
            },
        )
        .sort("created_at", -1)
        .limit(limit)
    )

    if not docs:
        return pd.DataFrame(columns=["timestamp"] + METRICS)

    df = pd.DataFrame(docs)
    if "created_at" not in df.columns:
        df["created_at"] = datetime.now()
    else:
        df["created_at"] = df["created_at"].fillna(datetime.now())

    df["timestamp"] = pd.to_datetime(df["created_at"], errors="coerce")
    df["timestamp"] = df["timestamp"].fillna(pd.Timestamp.now())
    df = df.sort_values("timestamp").reset_index(drop=True)

    for col in METRICS:
        df[col] = pd.to_numeric(df.get(col), errors="coerce")
        df[col] = df[col].interpolate(method="linear").ffill().bfill()
        if df[col].isna().all():
            df[col] = DEFAULT_BASELINES[col]

    return df


def _build_features(series: np.ndarray, hours_of_day: np.ndarray) -> np.ndarray:
    n = len(series)
    lag1 = np.roll(series, 1)
    lag1[0] = series[0]

    lag2 = np.roll(series, 2)
    lag2[:2] = series[0]

    roll3 = pd.Series(series).rolling(window=3, min_periods=1).mean().to_numpy()

    angle = 2.0 * np.pi * (hours_of_day / 24.0)
    sin_h = np.sin(angle)
    cos_h = np.cos(angle)

    step_idx = np.arange(n, dtype=float)
    return np.column_stack([step_idx, lag1, lag2, roll3, sin_h, cos_h])


def generate_greenhouse_forecast(horizon_hours: int = 24, step_hours: int = 2) -> dict:
    horizon_hours = max(2, min(int(horizon_hours), 168))
    step_hours = max(1, min(int(step_hours), 24))
    steps_count = max(1, horizon_hours // step_hours)

    df = load_history_dataframe()
    now = datetime.now()

    if len(df) < 4:
        
        forecast_rows = []
        for i in range(1, steps_count + 1):
            future_dt = now + timedelta(hours=i * step_hours)
            temp = DEFAULT_BASELINES["average_temperature"] + np.sin(i * 0.5) * 1.5
            hum = DEFAULT_BASELINES["average_humidity"] - np.sin(i * 0.5) * 2.0
            soil = max(18.0, DEFAULT_BASELINES["avg_soil_moisture"] - i * 0.6)
            light = max(0.0, DEFAULT_BASELINES["avg_light_level"] * max(0.0, np.sin(future_dt.hour * np.pi / 12)))
            status = calculate_predicted_status(float(temp), float(soil))

            forecast_rows.append(
                {
                    "timestamp_str": future_dt.strftime("%d.%m %H:%M"),
                    "average_temperature": round(float(temp), 1),
                    "average_humidity": round(float(hum), 1),
                    "avg_soil_moisture": round(float(soil), 1),
                    "avg_light_level": round(float(light), 0),
                    "predicted_status": status,
                }
            )
    else:
        models = {}
        current_series = {}
        for metric in METRICS:
            y = df[metric].to_numpy(dtype=float)
            hours = df["timestamp"].dt.hour.to_numpy(dtype=float)

            X_all = _build_features(y, hours)
            X_train = X_all[:-1]
            y_train = y[1:]

            model = make_pipeline(StandardScaler(), Ridge(alpha=1.0))
            model.fit(X_train, y_train)

            models[metric] = model
            current_series[metric] = y.copy()

        last_ts = df["timestamp"].iloc[-1].to_pydatetime()
        base_dt = max(last_ts, now)
        forecast_rows = []

        for step in range(1, steps_count + 1):
            future_dt = base_dt + timedelta(hours=step * step_hours)
            step_preds = {}

            for metric in METRICS:
                hist_arr = current_series[metric]
                hist_hours = np.full(len(hist_arr), future_dt.hour, dtype=float)
                feats = _build_features(hist_arr, hist_hours)[-1:]
                pred_val = float(models[metric].predict(feats)[0])

                if metric == "average_temperature":
                    pred_val = float(np.clip(pred_val, 5.0, 45.0))
                elif metric in ("average_humidity", "avg_soil_moisture"):
                    pred_val = float(np.clip(pred_val, 0.0, 100.0))
                elif metric == "avg_light_level":
                    pred_val = float(np.clip(pred_val, 0.0, 5000.0))

                step_preds[metric] = pred_val
                current_series[metric] = np.append(hist_arr, pred_val)

            status = calculate_predicted_status(
                step_preds["average_temperature"],
                step_preds["avg_soil_moisture"],
            )
            forecast_rows.append(
                {
                    "timestamp_str": future_dt.strftime("%d.%m %H:%M"),
                    "average_temperature": round(step_preds["average_temperature"], 1),
                    "average_humidity": round(step_preds["average_humidity"], 1),
                    "avg_soil_moisture": round(step_preds["avg_soil_moisture"], 1),
                    "avg_light_level": round(step_preds["avg_light_level"], 0),
                    "predicted_status": status,
                }
            )

    forecast_df = pd.DataFrame(forecast_rows)
    summary = {
        "history_records": int(len(df)),
        "horizon_hours": horizon_hours,
        "step_hours": step_hours,
        "avg_temp_forecast": round(float(forecast_df["average_temperature"].mean()), 1),
        "avg_humidity_forecast": round(float(forecast_df["average_humidity"].mean()), 1),
        "avg_soil_forecast": round(float(forecast_df["avg_soil_moisture"].mean()), 1),
        "avg_light_forecast": round(float(forecast_df["avg_light_level"].mean()), 0),
        "danger_steps": int((forecast_df["predicted_status"] == "danger").sum()),
        "warning_steps": int((forecast_df["predicted_status"] == "warning").sum()),
        "good_steps": int((forecast_df["predicted_status"] == "good").sum()),
    }

    return {
        "summary": summary,
        "rows": forecast_rows,
    }
