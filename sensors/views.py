from django.shortcuts import render, redirect
from pymongo.errors import PyMongoError
from .models import Sensor
from .forms import SensorForm
from .sensor_analytics import get_sensor_ml_dashboard_data
import pymongo
import os

MONGO_URI = os.getenv("MONGO_URI", "mongodb://localhost:27017/")

def sensor_list(request):
    sensors = []
    try:
        client = pymongo.MongoClient(MONGO_URI, serverSelectionTimeoutMS=2000)
        db = client["GreenBox_Sensors_DB"]
        sensors_collection = db["sensors"]
        sensors = list(sensors_collection.find())
    except PyMongoError:
        sensors = list(Sensor.objects.all().values())

    return render(request, "sensors/sensor_list.html", {"sensors": sensors})

def add_sensor(request):
    if request.method == 'POST':
        form = SensorForm(request.POST)
        if form.is_valid():
            form.save()
            return redirect('sensor_list')
    else:
        form = SensorForm()
    
    return render(request, 'sensors/add_sensor.html', {'form': form})

def sensor_ml_dashboard(request):
    data = get_sensor_ml_dashboard_data()
    return render(request, 'sensors/ml_dashboard.html', data)