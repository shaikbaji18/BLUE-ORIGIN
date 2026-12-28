from django.urls import path
from results import views

urlpatterns = [
    path('results/', views.result_dashboard_view, name='dashboard'),
    path('results/download-pdf/', views.download_result_pdf_view, name='download_pdf'),
]

