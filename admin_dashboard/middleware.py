import time
from django.http import JsonResponse
from django.shortcuts import redirect
from django.contrib.auth import logout
from django.contrib import messages

# 30 minutes sliding inactivity timeout in seconds (30 * 60 = 1800)
ADMIN_SESSION_TIMEOUT_SECONDS = 1800


def _is_ajax_request(request):
    return (
        request.headers.get('X-Requested-With') == 'XMLHttpRequest'
        or 'application/json' in request.META.get('HTTP_ACCEPT', '')
    )


class AdminSessionSecurityMiddleware:
    """
    Enterprise Security Middleware for BLUE ORIGIN Administrator Portal:
    1. Enforces a 30-minute sliding inactivity timeout before requiring re-login
       (active work keeps extending the window seamlessly without unexpected logouts).
    2. Throttles session timestamp writes (>=15s) to prevent SQLite write contention on refresh/parallel assets.
    3. Returns HTTP 401 JSON for expired AJAX mail/action requests instead of broken 302 HTML redirects.
    """
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        path = request.path

        # Apply to admin portal routes (/thuu/)
        if path.startswith('/thuu/') or path == '/thuu':
            is_auth_route = path in (
                '/thuu/login/',
                '/thuu/logout/',
            ) or path.startswith('/static/') or path.startswith('/media/')

            if not is_auth_route and request.user.is_authenticated:
                now = time.time()
                last_activity = request.session.get('admin_last_activity')

                if last_activity and (now - last_activity > ADMIN_SESSION_TIMEOUT_SECONDS):
                    logout(request)
                    msg = "Your administrator session timed out due to 30 minutes of inactivity. Please log in again."
                    if _is_ajax_request(request):
                        return JsonResponse({
                            'ok': False,
                            'title': 'Session Expired',
                            'message': msg,
                            'redirect': '/thuu/login/',
                            'level': 'warning',
                        }, status=401)
                    messages.warning(request, msg)
                    return redirect('admin_dashboard:login')

                if not request.session.get('admin_login_time') and request.user.is_staff:
                    request.session['admin_login_time'] = now

                # Throttle session writes so refreshing or concurrent page requests never lock SQLite
                if not last_activity or (now - last_activity >= 15):
                    request.session['admin_last_activity'] = now
                    request.session.set_expiry(ADMIN_SESSION_TIMEOUT_SECONDS)

        is_db_or_settings = (
            path == '/thuu/database'
            or path.startswith('/thuu/database/')
            or path == '/thuu/settings'
            or path.startswith('/thuu/settings/')
        )
        if (
            request.method == 'GET'
            and request.session.get('db_pin_unlocked_at')
            and not is_db_or_settings
            and not _is_ajax_request(request)
            and not request.headers.get('X-Korlance-Soft-Refresh')
            and not path.startswith('/static/')
            and not path.startswith('/media/')
            and path != '/favicon.ico'
            and (
                path.startswith('/thuu/')
                or path == '/thuu'
                or 'text/html' in (request.META.get('HTTP_ACCEPT') or '')
            )
        ):
            request.session.pop('db_pin_unlocked_at', None)

        response = self.get_response(request)

        # Restrictive Defense-in-Depth Browser Security Headers
        if not response.headers.get('Content-Security-Policy'):
            response['Content-Security-Policy'] = (
                "default-src 'self'; "
                "script-src 'self' 'unsafe-inline' https://cdn.jsdelivr.net https://cdnjs.cloudflare.com https://checkout.razorpay.com; "
                "style-src 'self' 'unsafe-inline' https://cdn.jsdelivr.net https://cdnjs.cloudflare.com https://fonts.googleapis.com; "
                "font-src 'self' https://fonts.gstatic.com https://cdnjs.cloudflare.com data:; "
                "img-src 'self' data: blob: https://www.google.com https://*.razorpay.com; "
                "media-src 'self' blob:; "
                "connect-src 'self' https://api.razorpay.com https://lumberjack.razorpay.com; "
                "frame-src 'self' https://api.razorpay.com https://checkout.razorpay.com; "
                "object-src 'none'; base-uri 'self'; frame-ancestors 'none'; "
                "form-action 'self' https://rzp.io https://*.razorpay.com https://api.razorpay.com;"
            )
        response.setdefault('Permissions-Policy', 'camera=(self), microphone=(self), geolocation=()')
        response.setdefault('X-Content-Type-Options', 'nosniff')
        if is_db_or_settings or path.startswith('/thuu/database-pin'):
            response['Cache-Control'] = 'no-store, no-cache, must-revalidate, max-age=0, private'
            response['Pragma'] = 'no-cache'
            response['Expires'] = '0'
        elif path.startswith('/thuu/') or path == '/thuu' or path.startswith('/exam/') or path.startswith('/results/'):
            response.setdefault('Cache-Control', 'no-store, private')
        return response
