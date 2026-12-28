from django.urls import path
from students import views

urlpatterns = [
    path('exam/verify-passkey/', views.passkey_verify_view, name='passkey_verify'),
    path('exam/resend-passkey/', views.resend_passkey_view, name='resend_passkey'),
    path('exam/invite/<str:token>/', views.invite_access_view, name='invite_access'),
]

