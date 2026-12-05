from datetime import datetime, timedelta
import numpy as np
import pandas as pd
from pymongo import MongoClient
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import train_test_split
from sklearn.metrics import accuracy_score

MONGO_URI = "mongodb://localhost:27017/"
USERS_DB = "GreenBox_Users_DB"


def _load_base_users():
    """Беремо користувачів з MongoDB, якщо база доступна, інакше — базовий список."""
    default_users = [
        {"name": "Анжеліка", "role": "Admin", "email": "anzhelika@greenbox.com"},
        {"name": "Микола", "role": "Operator", "email": "mykola@greenbox.com"},
        {"name": "Ірина", "role": "Analyst", "email": "iryna@greenbox.com"},
        {"name": "Роман", "role": "Security", "email": "roman@greenbox.com"},
        {"name": "External_API", "role": "Service", "email": "api@external.local"},
    ]
    try:
        client = MongoClient(MONGO_URI, serverSelectionTimeoutMS=1500)
        docs = list(client[USERS_DB]["users"].find({}, {"_id": 0}))
        return docs if docs else default_users
    except Exception:
        return default_users


def _build_access_dataframe():
    """Формує DataFrame подій доступу (з урахуванням користувачів та загроз із MongoDB)."""
    users = _load_base_users()
    now = datetime.now()
    rows = []

    role_risk_map = {
        "admin": 1,
        "main operator": 1,
        "operator": 2,
        "analyst": 2,
        "security": 2,
        "service": 4,
    }

    # Генеруємо набір подій доступу на основі реальних користувачів
    for idx in range(60):
        u = users[idx % len(users)]
        role_str = str(u.get("role", "Operator"))
        role_code = role_risk_map.get(role_str.lower(), 3)

        # Частина подій — нічні або часті запити (потенційно підозрілі)
        is_anomalous_pattern = (idx % 7 == 0) or (role_code >= 4 and idx % 3 == 0)
        hour = int(np.random.choice([1, 2, 3, 23])) if is_anomalous_pattern else int(np.random.randint(8, 21))
        req_per_min = int(np.random.randint(35, 120)) if is_anomalous_pattern else int(np.random.randint(2, 18))
        failed_attempts = int(np.random.randint(3, 10)) if is_anomalous_pattern else int(np.random.randint(0, 1))

        rows.append({
            "timestamp": (now - timedelta(hours=60 - idx)).strftime("%Y-%m-%d %H:%M"),
            "user": u.get("name", "Unknown"),
            "role": role_str,
            "role_code": role_code,
            "hour": hour,
            "requests_per_min": req_per_min,
            "failed_attempts": failed_attempts,
            "status": "suspicious" if is_anomalous_pattern else "normal",
        })

    # Якщо в cyber_threats є записи, додаємо їх як події підозрілого доступу
    try:
        client = MongoClient(MONGO_URI, serverSelectionTimeoutMS=1500)
        threats = list(client[USERS_DB]["cyber_threats"].find({}, {"_id": 0}).limit(10))
        for t in threats:
            rows.append({
                "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M"),
                "user": t.get("target_node", "MQTT_Node"),
                "role": "External",
                "role_code": 4,
                "hour": 2,
                "requests_per_min": 65,
                "failed_attempts": 5,
                "status": "suspicious",
            })
    except Exception:
        pass

    return pd.DataFrame(rows)


def get_access_dashboard_data():
    df = _build_access_dataframe()

    # Статистика через pandas та numpy
    total_events = int(len(df))
    suspicious_count = int((df["status"] == "suspicious").sum())
    normal_count = int(total_events - suspicious_count)

    req_array = df["requests_per_min"].to_numpy(dtype=float)
    avg_req_per_min = round(float(np.mean(req_array)), 1)
    max_req_per_min = int(np.max(req_array))

    # Групування по ролях через pandas
    role_stats_df = (
        df.groupby("role", as_index=False)
        .agg(
            events_count=("user", "count"),
            avg_requests=("requests_per_min", "mean"),
            suspicious_events=("status", lambda s: int((s == "suspicious").sum())),
        )
        .sort_values(by="events_count", ascending=False)
    )
    role_stats_df["avg_requests"] = role_stats_df["avg_requests"].round(1)
    role_stats = role_stats_df.to_dict(orient="records")

    # Навчання моделі Scikit-learn (RandomForestClassifier) для класифікації доступу
    features = df[["hour", "requests_per_min", "failed_attempts", "role_code"]].to_numpy()
    labels = (df["status"] == "suspicious").astype(int).to_numpy()

    X_train, X_test, y_train, y_test = train_test_split(
        features, labels, test_size=0.25, random_state=42, stratify=labels
    )
    model = RandomForestClassifier(n_estimators=50, random_state=42)
    model.fit(X_train, y_train)

    y_pred = model.predict(X_test)
    model_accuracy = round(float(accuracy_score(y_test, y_pred)) * 100, 1)

    # Прогноз моделі для кожного рядка з таблиці
    df["ml_prediction"] = np.where(model.predict(features) == 1, "Підозрілий", "Нормальний")
    recent_events = df.tail(15).iloc[::-1].to_dict(orient="records")

    return {
        "total_events": total_events,
        "normal_count": normal_count,
        "suspicious_count": suspicious_count,
        "avg_req_per_min": avg_req_per_min,
        "max_req_per_min": max_req_per_min,
        "model_accuracy": model_accuracy,
        "role_stats": role_stats,
        "recent_events": recent_events,
    }