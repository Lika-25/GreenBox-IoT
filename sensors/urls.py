from django.urls import path
from . import views

urlpatterns = [
    path('', views.sensor_list, name='sensor_list'),
    path('add/', views.add_sensor, name='add_sensor'),
    path('ml/', views.sensor_ml_dashboard, name='sensor_ml_dashboard'),
]