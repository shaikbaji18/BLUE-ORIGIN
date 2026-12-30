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
    # Clean Homepage Routes (/homepage/, /hompage, /, /korlance/homepage/ all work smoothly)
    path('', lambda request: redirect('home', permanent=False), name='root_redirect'),
    path('homepage', lambda request: redirect('home', permanent=False)),
    path('homepage/', home_view, name='home'),
    path('hompage', lambda request: redirect('home', permanent=False)),
    path('hompage/', lambda request: redirect('home', permanent=False)),
    path('korlance/homepage', lambda request: redirect('home', permanent=False)),
    path('korlance/homepage/', lambda request: redirect('home', permanent=False)),

    # Public Portal (Leads API + Course Enrollment + Razorpay Checkout)
    path('', include(('portal.urls', 'portal'), namespace='portal')),

    # Korlance Invite-Only Exam Portal (Passkey + Exam + Results + Offer)
    path('', include(('students.urls', 'students'), namespace='students')),
    path('', include(('examinations.urls', 'examinations'), namespace='examinations')),
    path('', include(('results.urls', 'results'), namespace='results')),
    path('', include(('payments.urls', 'payments'), namespace='payments')),
    path('api/proctoring/', include(('proctoring.urls', 'proctoring'), namespace='proctoring')),

    # Korlance Corporate Admin Portal mapped strictly to /thuu/ and /thuu (/admin removed -> 404)
    path('thuu', lambda request: redirect('/thuu/', permanent=False)),
    path('thuu/', include(('admin_dashboard.urls', 'admin_dashboard'), namespace='admin_dashboard')),
    
    # Django Built-in Admin (available at /django-admin/)
    path('django-admin/', admin.site.urls),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
    urlpatterns += static(settings.STATIC_URL, document_root=settings.STATICFILES_DIRS[0])
