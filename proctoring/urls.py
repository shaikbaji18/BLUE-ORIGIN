from django.urls import path
from proctoring import views

urlpatterns = [
    path('log/', views.log_incident_api, name='log_incident'),
]

