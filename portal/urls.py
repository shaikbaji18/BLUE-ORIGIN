from django.urls import path
from portal import views

urlpatterns = [
    path('domains/', views.all_domains_view, name='all_domains'),
    path('courses/<slug:course_slug>/', views.course_detail_view, name='course_detail'),
    path('api/leads/apply/', views.submit_internship_lead_api, name='submit_lead'),
    path('enroll/', views.course_enroll_view, name='enroll'),
    path('enroll/<slug:course_slug>/', views.course_enroll_view, name='enroll_course'),
    path('enroll/upi/<str:enrollment_token>/', views.course_upi_checkout_view, name='course_upi_checkout'),
    path('enroll/upi/<str:enrollment_token>/status/', views.course_upi_status_view, name='course_upi_status'),
    path('api/enroll/create-order/', views.create_enrollment_order_api, name='create_enrollment_order'),
    path('api/enroll/verify-payment/', views.verify_enrollment_payment_api, name='verify_enrollment_payment'),
    path('receipt/course/<str:enrollment_token>/', views.course_receipt_view, name='course_receipt'),
    path('receipt/offer/<str:offer_token>/', views.offer_receipt_view, name='offer_receipt'),
    # Public Domains & Moderated Reviews API
    path('api/domains/', views.domains_api_view, name='domains_api'),
    path('api/reviews/', views.reviews_list_api_view, name='reviews_list_api'),
    path('api/reviews/submit/', views.reviews_submit_api_view, name='reviews_submit_api'),
    path('api/reviews/moderation-log/', views.reviews_moderation_log_api_view, name='reviews_moderation_log_api'),
]
