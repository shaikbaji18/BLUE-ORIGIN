"""
Django settings for korlance_portal project.
Enterprise-Grade Online Examination & Proctored Assessment Platform
KORLANCE PRIVATE LIMITED - BUILD TODAY, LEAD TOMORROW.
"""

from pathlib import Path
import os
from django.core.exceptions import ImproperlyConfigured

BASE_DIR = Path(__file__).resolve().parent.parent

try:
    from dotenv import load_dotenv
    load_dotenv(BASE_DIR / '.env')
except ImportError:
    pass

_debug_raw = os.environ.get('DJANGO_DEBUG') or os.environ.get('DEBUG') or 'False'
DEBUG = _debug_raw.strip().lower() in ('true', '1', 't', 'yes')

_raw_secret = os.environ.get('DJANGO_SECRET_KEY') or os.environ.get('SECRET_KEY') or ''
if not DEBUG and (not _raw_secret or _raw_secret == 'replace-with-strong-random-secret-key'):
    raise ImproperlyConfigured('DJANGO_SECRET_KEY or SECRET_KEY must be set to a strong value when DEBUG is False.')
SECRET_KEY = _raw_secret or 'korlance-local-dev-only-key-change-before-deploy'

_hosts_raw = os.environ.get('DJANGO_ALLOWED_HOSTS') or os.environ.get('ALLOWED_HOSTS') or ''
if _hosts_raw.strip() and _hosts_raw.strip() != '*':
    ALLOWED_HOSTS = [h.strip() for h in _hosts_raw.split(',') if h.strip()]
else:
    ALLOWED_HOSTS = [
        'korlance.pythonanywhere.com',
        'www.korlance.pythonanywhere.com',
        'korlanceexam.pythonanywhere.com',
        'korlancerecruitment.pythonanywhere.com',
        'www.korlancerecruitment.pythonanywhere.com',
        'localhost',
        '127.0.0.1',
        '[::1]',
    ]
for _local_host in ('localhost', '127.0.0.1', 'testserver'):
    if _local_host not in ALLOWED_HOSTS:
        ALLOWED_HOSTS.append(_local_host)

SECURE_PROXY_SSL_HEADER = ('HTTP_X_FORWARDED_PROTO', 'https')
USE_X_FORWARDED_HOST = False
USE_X_FORWARDED_PORT = False

CSRF_TRUSTED_ORIGINS = [
    'https://*.onrender.com',
    'https://*.koyeb.app',
    'https://*.pythonanywhere.com',
    'https://korlance.pythonanywhere.com',
    'https://www.korlance.pythonanywhere.com',
    'https://korlanceexam.pythonanywhere.com',
    'https://korlancerecruitment.pythonanywhere.com',
    'https://www.korlancerecruitment.pythonanywhere.com',
]
if DEBUG:
    CSRF_TRUSTED_ORIGINS.extend([
        'http://localhost:8000',
        'http://127.0.0.1:8000',
    ])
csrf_env = os.environ.get('CSRF_TRUSTED_ORIGINS', '')
if csrf_env:
    CSRF_TRUSTED_ORIGINS.extend([origin.strip() for origin in csrf_env.split(',') if origin.strip()])

# Application definition
INSTALLED_APPS = [
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
    
    # Korlance Platform Apps
    'core',
    'domains',
    'students',
    'questions',
    'examinations',
    'proctoring',
    'results',
    'email_service',
    'admin_dashboard',
    'payments',
    'portal',
]

MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware',
    'django.middleware.gzip.GZipMiddleware',
    'whitenoise.middleware.WhiteNoiseMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'admin_dashboard.middleware.AdminSessionSecurityMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
]

ROOT_URLCONF = 'korlance_portal.urls'

TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [BASE_DIR / 'templates'],
        'APP_DIRS': True,
        'OPTIONS': {
            'context_processors': [
                'django.template.context_processors.debug',
                'django.template.context_processors.request',
                'django.contrib.auth.context_processors.auth',
                'django.contrib.messages.context_processors.messages',
                'core.context_processors.korlance_context',
            ],
        },
    },
]

WSGI_APPLICATION = 'korlance_portal.wsgi.application'

_pg_host = os.environ.get('PG_DB_HOST', '').strip()
_pg_name = os.environ.get('PG_DB_NAME', '').strip()
if _pg_host and _pg_name:
    DATABASES = {
        'default': {
            'ENGINE': 'django.db.backends.postgresql',
            'NAME': _pg_name,
            'USER': os.environ.get('PG_DB_USER', 'postgres'),
            'PASSWORD': os.environ.get('PG_DB_PASSWORD', ''),
            'HOST': _pg_host,
            'PORT': os.environ.get('PG_DB_PORT', '5432'),
            'CONN_MAX_AGE': 60,
        }
    }
else:
    DATABASES = {
        'default': {
            'ENGINE': 'django.db.backends.sqlite3',
            'NAME': BASE_DIR / 'db.sqlite3',
            'CONN_MAX_AGE': 60,
            'OPTIONS': {
                'timeout': 30,
            },
        }
    }

CACHES = {
    'default': {
        'BACKEND': 'django.core.cache.backends.locmem.LocMemCache',
        'LOCATION': 'korlance-fast-cache',
        'OPTIONS': {
            'MAX_ENTRIES': 5000,
        },
    }
}

AUTH_PASSWORD_VALIDATORS = [
    {
        'NAME': 'django.contrib.auth.password_validation.UserAttributeSimilarityValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.MinimumLengthValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.CommonPasswordValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.NumericPasswordValidator',
    },
]

LANGUAGE_CODE = 'en-us'
TIME_ZONE = 'Asia/Kolkata'
USE_I18N = True
USE_TZ = True

# Static files
STATIC_URL = '/static/'
STATICFILES_DIRS = [BASE_DIR / 'static']
STATIC_ROOT = BASE_DIR / 'staticfiles'
STATIC_ROOT.mkdir(parents=True, exist_ok=True)
WHITENOISE_MAX_AGE = 86400 if not DEBUG else 0
STORAGES = {
    'default': {
        'BACKEND': 'django.core.files.storage.FileSystemStorage',
    },
    'staticfiles': {
        'BACKEND': 'whitenoise.storage.CompressedStaticFilesStorage',
    },
}

# Media files (Excel imports, Generated PDF Reports)
MEDIA_URL = '/media/'
MEDIA_ROOT = BASE_DIR / 'media'
MEDIA_ROOT.mkdir(parents=True, exist_ok=True)

# Console logging for cloud diagnostics (Render, Heroku, etc.)
LOGGING = {
    'version': 1,
    'disable_existing_loggers': False,
    'formatters': {
        'standard': {
            'format': '[%(asctime)s] %(levelname)s in %(name)s: %(message)s'
        },
    },
    'handlers': {
        'console': {
            'class': 'logging.StreamHandler',
            'formatter': 'standard',
        },
    },
    'root': {
        'handlers': ['console'],
        'level': 'INFO',
    },
    'loggers': {
        'django.request': {
            'handlers': ['console'],
            'level': 'ERROR',
            'propagate': False,
        },
    },
}

DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'

# Session, Cookie & Security Header Configuration
SESSION_EXPIRE_AT_BROWSER_CLOSE = True
SESSION_COOKIE_AGE = 1800  # 30 minutes sliding inactivity expiry
SESSION_SAVE_EVERY_REQUEST = True
SESSION_COOKIE_HTTPONLY = True
SESSION_COOKIE_SAMESITE = 'Lax'
CSRF_COOKIE_SAMESITE = 'Lax'
SECURE_CONTENT_TYPE_NOSNIFF = True
SECURE_REFERRER_POLICY = 'same-origin'
X_FRAME_OPTIONS = 'DENY'
DATA_UPLOAD_MAX_MEMORY_SIZE = 5 * 1024 * 1024
FILE_UPLOAD_MAX_MEMORY_SIZE = 5 * 1024 * 1024

if not DEBUG:
    SESSION_COOKIE_SECURE = True
    CSRF_COOKIE_SECURE = True
    SECURE_HSTS_SECONDS = 31536000
    SECURE_HSTS_INCLUDE_SUBDOMAINS = True
    SECURE_SSL_REDIRECT = os.environ.get('SECURE_SSL_REDIRECT', 'True').strip().lower() in ('true', '1', 't')

# Default Email Configuration (Overridden by SystemSetting dynamically in email_service)
EMAIL_BACKEND = 'django.core.mail.backends.smtp.EmailBackend'
EMAIL_HOST = os.environ.get('EMAIL_HOST', 'smtp.gmail.com')
EMAIL_PORT = int(os.environ.get('EMAIL_PORT', 587))
EMAIL_USE_TLS = os.environ.get('EMAIL_USE_TLS', 'True').lower() == 'true'
EMAIL_TIMEOUT = int(os.environ.get('EMAIL_TIMEOUT', 10))
EMAIL_HOST_USER = os.environ.get('EMAIL_HOST_USER', 'korlancehr@gmail.com')
EMAIL_HOST_PASSWORD = os.environ.get('EMAIL_HOST_PASSWORD', '')
DEFAULT_FROM_EMAIL = os.environ.get('DEFAULT_FROM_EMAIL', 'KORLANCE Recruitment <korlancehr@gmail.com>').strip('"\'')
SERVER_EMAIL = os.environ.get('SERVER_EMAIL', 'korlancehr@gmail.com').strip('"\'')

# Admin notification recipient
ADMIN_DEFAULT_EMAIL = os.environ.get('ADMIN_DEFAULT_EMAIL', 'korlancehr@gmail.com').strip('"\'')
