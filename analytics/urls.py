from django.urls import path
from . import views

app_name = 'analytics'

urlpatterns = [
    path('', views.analytics_dashboard, name='dashboard'),
    path('access/', views.access_statistics_dashboard, name='access_dashboard'),
    path("forecast/", views.forecast_dashboard, name="forecast_dashboard"),
]
