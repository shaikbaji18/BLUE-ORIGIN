from django.urls import path
from payments import views

urlpatterns = [
    path('offer/<str:token>/', views.candidate_offer_view, name='candidate_offer'),
    path('offer/<str:token>/proceed/', views.candidate_offer_proceed_view, name='candidate_offer_proceed'),
    path('offer/<str:token>/upi/', views.candidate_upi_checkout_view, name='candidate_upi_checkout'),
    path('offer/<str:token>/upi-refresh/', views.candidate_upi_refresh_view, name='candidate_upi_refresh'),
    path('offer/<str:token>/upi-status/', views.candidate_upi_status_view, name='candidate_upi_status'),
    path('offer/<str:token>/request-partial/', views.candidate_request_partial_view, name='candidate_request_partial'),
    path('offer/<str:token>/welcome/', views.candidate_payment_welcome_view, name='candidate_welcome'),
    path('offer/<str:token>/letter/', views.candidate_offer_letter_view, name='candidate_offer_letter'),
    path('upi/admin-action/<str:signed_token>/', views.upi_admin_quick_action_view, name='upi_admin_quick_action'),
    path('webhooks/razorpay/', views.razorpay_webhook_view, name='razorpay_webhook'),
    path('webhooks/youpi/', views.youpi_webhook_view, name='youpi_webhook'),
]
