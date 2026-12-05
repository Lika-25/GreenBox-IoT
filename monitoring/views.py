import os
import pymongo
from pymongo.errors import PyMongoError
from django.views import generic
from django.urls import reverse_lazy
from django.shortcuts import render
from .models import GreenhouseInfo
from .forms import GreenhouseInfoForm

MONGO_URI = os.getenv("MONGO_URI", "mongodb://localhost:27017/")


class DashboardView(generic.ListView):
    model = GreenhouseInfo
    context_object_name = "greenhouses"
    template_name = "dashboard.html"


class AddInfoView(generic.CreateView):
    form_class = GreenhouseInfoForm
    template_name = "add_info.html"
    success_url = reverse_lazy("dashboard")


def user_list_view(request):
    users = []
    db_error = None
    try:
        client = pymongo.MongoClient(MONGO_URI, serverSelectionTimeoutMS=2000)
        db = client["GreenBox_Users_DB"]
        users = list(db["users"].find())
    except PyMongoError as exc:
        db_error = str(exc)

    return render(request, "user_list.html", {"users": users, "db_error": db_error})