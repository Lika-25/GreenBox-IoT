import os
from datetime import datetime
from django.shortcuts import render, redirect
import pymongo
from pymongo.errors import PyMongoError
from .forecasting import generate_greenhouse_forecast
from .forms import AnalyticsFilterForm, AnalyticsReportForm
from .access_analytics import get_access_dashboard_data

MONGO_URI = os.getenv("MONGO_URI", "mongodb://localhost:27017/")

def _get_reports_collection():
    client = pymongo.MongoClient(MONGO_URI, serverSelectionTimeoutMS=2000)
    db = client["GreenBox_Analytics_DB"]
    return db["analytics_reports"]


def analytics_dashboard(request):
    filter_form = AnalyticsFilterForm(request.GET or None)
    report_form = AnalyticsReportForm(request.POST or None)
    db_error = None

    if request.method == "POST" and report_form.is_valid():
        cleaned_data = report_form.cleaned_data

        average_temperature = cleaned_data["average_temperature"]
        avg_soil_moisture = cleaned_data["avg_soil_moisture"]

        if average_temperature > 30.0 or avg_soil_moisture < 20.0:
            plant_health_status = "danger"
        elif (25.0 < average_temperature <= 30.0) or (20.0 <= avg_soil_moisture < 35.0):
            plant_health_status = "warning"
        else:
            plant_health_status = "good"

        new_report = {
            "title": cleaned_data["title"],
            "created_at": datetime.now(),
            "average_temperature": average_temperature,
            "average_humidity": cleaned_data["average_humidity"],
            "avg_soil_moisture": avg_soil_moisture,
            "avg_light_level": cleaned_data["avg_light_level"],
            "plant_health_status": plant_health_status,
            "notes": cleaned_data.get("notes", ""),
        }
        try:
            reports_collection = _get_reports_collection()
            reports_collection.insert_one(new_report)
            return redirect("analytics:dashboard")
        except PyMongoError as exc:
            db_error = str(exc)

    query = {}
    if filter_form.is_valid():
        date_from = filter_form.cleaned_data.get("date_from")
        date_to = filter_form.cleaned_data.get("date_to")
        if date_from and date_to:
            query["created_at"] = {
                "$gte": datetime.combine(date_from, datetime.min.time()),
                "$lte": datetime.combine(date_to, datetime.max.time()),
            }

    reports = []
    try:
        reports_collection = _get_reports_collection()
        reports = list(reports_collection.find(query).sort("_id", -1))
    except PyMongoError as exc:
        if not db_error:
            db_error = str(exc)

    context = {
        "reports": reports,
        "filter_form": filter_form,
        "report_form": report_form,
        "db_error": db_error,
    }
    return render(request, "analytics/analytics_dashboard.html", context)


def access_statistics_dashboard(request):
    data = get_access_dashboard_data()
    return render(request, "analytics/access_dashboard.html", data)


def forecast_dashboard(request):
    horizon = int(request.GET.get("horizon", 24))
    step = int(request.GET.get("step", 2))
    forecast_data = generate_greenhouse_forecast(horizon_hours=horizon, step_hours=step)

    return render(
        request,
        "analytics/forecast_dashboard.html",
        {
            "summary": forecast_data["summary"],
            "rows": forecast_data["rows"],
            "selected_horizon": horizon,
            "selected_step": step,
        },
    )