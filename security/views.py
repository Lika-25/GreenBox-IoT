from django.shortcuts import render, redirect, get_object_or_404
from django.views.decorators.http import require_POST
from pymongo import MongoClient
from bson.objectid import ObjectId
from .forms import MongoSecurityForm, CATEGORY_CHOICES, PROFILE_CHOICES
from datetime import datetime
from django.http import JsonResponse
from .attack_generator import run_attack
from .attack_ml import get_ml_bundle, classify_packet
import os

MONGO_URI = os.getenv("MONGO_URI", "mongodb://localhost:27017/")

CATEGORY_MAP = dict(CATEGORY_CHOICES)
PROFILE_MAP = dict(PROFILE_CHOICES)

def get_threats_collection():
    client = MongoClient(MONGO_URI)
    return client["GreenBox_Users_DB"]["cyber_threats"]

def security_list(request):
    col = get_threats_collection()
    raw_threats = list(col.find().sort("_id", -1))
    
    threats = []
    for item in raw_threats:
        item['id_str'] = str(item['_id'])
        item['category_display'] = CATEGORY_MAP.get(item.get('category'), item.get('category', '—'))
        item['profile_display'] = PROFILE_MAP.get(item.get('attack_profile', 'none'), 'Без симулятора')
        threats.append(item)
        
    return render(request, 'security/security_list.html', {'threats': threats})

def add_security(request):
    if request.method == 'POST':
        form = MongoSecurityForm(request.POST)
        if form.is_valid():
            col = get_threats_collection()
            
            count = col.count_documents({})
            new_id = f"THR-{count + 1:03d}"
            
            new_threat = form.cleaned_data
            new_threat['threat_id'] = new_id
            new_threat['created_at'] = datetime.now()
            
            col.insert_one(new_threat)
            return redirect('security_list')
    else:
        form = MongoSecurityForm()
    return render(request, 'security/add_security.html', {'form': form})

@require_POST
def toggle_threat_status(request, threat_id):
    col = get_threats_collection()
    threat = col.find_one({"_id": ObjectId(threat_id)})
    if threat:
        new_status = "neutralized" if threat.get("status") == "active" else "active"
        col.update_one({"_id": ObjectId(threat_id)}, {"$set": {"status": new_status}})
    return redirect('security_list')

@require_POST
def delete_threat(request, threat_id):
    col = get_threats_collection()
    col.delete_one({"_id": ObjectId(threat_id)})
    return redirect('security_list')


@require_POST
def simulate_attack(request, threat_id):
    col = get_threats_collection()
    threat = col.find_one({"_id": ObjectId(threat_id)})
    if not threat:
        return JsonResponse({"status": "error", "logs": ["Загрозу не знайдено в БД."]}, status=404)

    profile = threat.get("attack_profile", "none")
    is_neutralized = threat.get("status") == "neutralized"
    result = run_attack(profile=profile, threat_name=threat.get("name", "Unknown"), is_neutralized=is_neutralized)
    return JsonResponse(result)

def security_ml_dashboard(request):
    bundle = get_ml_bundle()
    prediction = None
    form_values = {
        "average_temperature": 23.5,
        "average_humidity": 60.0,
        "avg_soil_moisture": 45.0,
        "avg_light_level": 1000.0,
        "packet_rate": 1.0,
        "has_valid_token": 1,
    }

    if request.method == "POST":
        try:
            form_values = {
                "average_temperature": float(request.POST.get("average_temperature", 23.5)),
                "average_humidity": float(request.POST.get("average_humidity", 60.0)),
                "avg_soil_moisture": float(request.POST.get("avg_soil_moisture", 45.0)),
                "avg_light_level": float(request.POST.get("avg_light_level", 1000.0)),
                "packet_rate": float(request.POST.get("packet_rate", 1.0)),
                "has_valid_token": int(request.POST.get("has_valid_token", 1)),
            }
            prediction = classify_packet(form_values)
        except ValueError:
            prediction = {"error": "Перевірте коректність введених числових значень."}

        if request.headers.get("X-Requested-With") == "XMLHttpRequest":
            return JsonResponse(prediction)

    context = {
        "accuracy": bundle["accuracy"],
        "total_samples": bundle["total_samples"],
        "train_samples": bundle["train_samples"],
        "test_samples": bundle["test_samples"],
        "importances": bundle["importances"],
        "class_counts": bundle["class_counts"],
        "form_values": form_values,
        "prediction": prediction,
    }
    return render(request, "security/security_ml.html", context)