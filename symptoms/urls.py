from django.urls import path

from . import views

urlpatterns = [
    path('', views.index, name='index'),
    path('api/patients/<str:patient_id>/symptoms/', views.patient_symptoms, name='patient_symptoms'),
    path('api/patients/<str:patient_id>/severity-trend/', views.severity_trend, name='severity_trend'),
]
