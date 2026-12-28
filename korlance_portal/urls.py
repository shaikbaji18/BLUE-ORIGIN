"""
URL configuration for korlance_portal project.
"""

from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static
from django.shortcuts import redirect

from portal.views import home_view

# Restrict Django built-in Admin strictly to active superusers
admin.site.has_permission = lambda request: bool(request.user.is_active and request.user.is_superuser)

urlpatterns = [
    # Clean Homepage Routes (/homepage/, /hompage, /, /blue-origin/homepage/ all work smoothly)
    path('', lambda request: redirect('home', permanent=False), name='root_redirect'),
    path('homepage', lambda request: redirect('home', permanent=False)),
    path('homepage/', home_view, name='home'),
    path('hompage', lambda request: redirect('home', permanent=False)),
    path('hompage/', lambda request: redirect('home', permanent=False)),
    path('blue-origin/homepage', lambda request: redirect('home', permanent=False)),
    path('blue-origin/homepage/', lambda request: redirect('home', permanent=False)),

    # Public Portal (Leads API + Course Enrollment + Dynamic UPI Checkout)
    path('', include(('portal.urls', 'portal'), namespace='portal')),

    # Payment Offers, Dynamic UPI Checkout & Offer Letters (Exam/Interview routes removed)
    path('', include(('payments.urls', 'payments'), namespace='payments')),

    # Corporate Admin Portal mapped strictly to /thuu/ and /thuu (/admin removed -> 404)
    path('thuu', lambda request: redirect('/thuu/', permanent=False)),
    path('thuu/', include(('admin_dashboard.urls', 'admin_dashboard'), namespace='admin_dashboard')),
    
    # Django Built-in Admin (available at /django-admin/)
    path('django-admin/', admin.site.urls),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
    urlpatterns += static(settings.STATIC_URL, document_root=settings.STATICFILES_DIRS[0])
