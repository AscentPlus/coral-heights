from pathlib import Path
import environ
from django.core.exceptions import ImproperlyConfigured

# Build paths inside the project like this: BASE_DIR / 'subdir'.
BASE_DIR = Path(__file__).resolve().parent.parent

# Initialize django-environ
env = environ.Env(
    DEBUG=(bool, False)
)

# Read .env file if present
env_file = BASE_DIR / '.env'
if env_file.exists():
    environ.Env.read_env(str(env_file))

# Security & environment settings
INSECURE_DEV_SECRET_KEY = 'django-insecure-development-key-change-in-production'
SECRET_KEY = env('SECRET_KEY', default=INSECURE_DEV_SECRET_KEY)
DEBUG = env.bool('DEBUG', default=False)

if not DEBUG and (not SECRET_KEY or SECRET_KEY == INSECURE_DEV_SECRET_KEY):
    raise ImproperlyConfigured(
        "SECRET_KEY must be configured with a secure, unique value when DEBUG is False."
    )

ALLOWED_HOSTS = env.list('ALLOWED_HOSTS', default=['localhost', '127.0.0.1'])
CSRF_TRUSTED_ORIGINS = env.list(
    'CSRF_TRUSTED_ORIGINS',
    default=[
        'http://localhost:8000',
        'http://127.0.0.1:8000',
        'http://localhost:8005',
        'http://127.0.0.1:8005',
    ]
)

# Application definition
INSTALLED_APPS = [
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',

    # Third party apps
    'csp',

    # Local apps
    'content',
    'bookings',
    'enquiries',
    'staff_panel',
    'hotel_info',
    'chatbot',
]

MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
    'csp.middleware.CSPMiddleware',
]

ROOT_URLCONF = 'config.urls'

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
                'content.context_processors.contact_info',
                'content.context_processors.asset_cdn',
                'staff_panel.context_processors.staff_panel_context',
                'bookings.context_processors.booking_constants',
            ],
        },
    },
]

WSGI_APPLICATION = 'config.wsgi.application'

# Database configuration (PostgreSQL if DATABASE_URL is set, otherwise fallback to SQLite for local dev)
database_url = env('DATABASE_URL', default='').strip()
if not DEBUG and not database_url:
    raise ImproperlyConfigured(
        "DATABASE_URL must be configured when DEBUG is False. SQLite fallback is only permitted in development (DEBUG=True)."
    )

DATABASES = {
    'default': env.db('DATABASE_URL', default=f'sqlite:///{BASE_DIR / "db.sqlite3"}')
}

# Cache configuration (locmem for dev, database cache for production multi-worker consistency)
default_cache_url = 'locmemcache://' if DEBUG else 'dbcache://cache_table'
CACHES = {
    'default': env.cache_url('CACHE_URL', default=default_cache_url)
}

# Password validation
AUTH_PASSWORD_VALIDATORS = [
    {'NAME': 'django.contrib.auth.password_validation.UserAttributeSimilarityValidator'},
    {'NAME': 'django.contrib.auth.password_validation.MinimumLengthValidator'},
    {'NAME': 'django.contrib.auth.password_validation.CommonPasswordValidator'},
    {'NAME': 'django.contrib.auth.password_validation.NumericPasswordValidator'},
]

# Internationalization
LANGUAGE_CODE = 'en-us'
TIME_ZONE = 'Asia/Kolkata'
USE_I18N = True
USE_TZ = True

# Static files (CSS, JavaScript, Images)
STATIC_URL = '/static/'
STATICFILES_DIRS = [BASE_DIR / 'static']
STATIC_ROOT = BASE_DIR / 'staticfiles'

# Media files (Uploaded images & attachments)
MEDIA_URL = '/media/'
MEDIA_ROOT = BASE_DIR / 'media'

# External Object Storage / CDN base URL for large static assets (e.g., https://assets.myresidents.in)
ASSET_CDN_URL = env('ASSET_CDN_URL', default='').rstrip('/')

# Cloudflare R2 Media Storage (optional — falls back to local FileSystemStorage when unset)
R2_BUCKET_NAME = env('R2_BUCKET_NAME', default='')
R2_ACCOUNT_ID = env('R2_ACCOUNT_ID', default='')
R2_ACCESS_KEY_ID = env('R2_ACCESS_KEY_ID', default='')
R2_SECRET_ACCESS_KEY = env('R2_SECRET_ACCESS_KEY', default='')
R2_MEDIA_LOCATION = env('R2_MEDIA_LOCATION', default='media').strip('/')
_raw_r2_domain = env('R2_CUSTOM_DOMAIN', default='') or ASSET_CDN_URL
R2_CUSTOM_DOMAIN = _raw_r2_domain.replace('https://', '').replace('http://', '').strip().rstrip('/')
_R2_PUBLIC_ORIGIN = f"https://{R2_CUSTOM_DOMAIN}" if R2_CUSTOM_DOMAIN else ''

import sys
_IS_TEST_RUN = 'test' in sys.argv
USE_R2_MEDIA = (
    not _IS_TEST_RUN
    and bool(R2_BUCKET_NAME and R2_ACCOUNT_ID and R2_ACCESS_KEY_ID and R2_SECRET_ACCESS_KEY)
)

if USE_R2_MEDIA:
    _r2_options = {
        "bucket_name": R2_BUCKET_NAME,
        "endpoint_url": f"https://{R2_ACCOUNT_ID}.r2.cloudflarestorage.com",
        "access_key": R2_ACCESS_KEY_ID,
        "secret_key": R2_SECRET_ACCESS_KEY,
        "region_name": "auto",
        "signature_version": "s3v4",
        "location": R2_MEDIA_LOCATION,
        "file_overwrite": False,
        "default_acl": None,
        "querystring_auth": False,
    }
    if R2_CUSTOM_DOMAIN:
        _r2_options["custom_domain"] = R2_CUSTOM_DOMAIN
    _default_storage = {
        "BACKEND": "storages.backends.s3.S3Storage",
        "OPTIONS": _r2_options,
    }
else:
    _default_storage = {
        "BACKEND": "django.core.files.storage.FileSystemStorage",
    }

STORAGES = {
    "default": _default_storage,
    "staticfiles": {
        "BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage",
    },
}

# WhiteNoise static storage handling (enabled if whitenoise package is installed in environment)
try:
    MIDDLEWARE.insert(1, 'whitenoise.middleware.WhiteNoiseMiddleware')
    WHITENOISE_MANIFEST_STRICT = False
    WHITENOISE_USE_FINDERS = True
    STORAGES["staticfiles"] = {
        "BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage" if DEBUG else "config.storage.SafeCompressedManifestStaticFilesStorage",
    }
except ImportError:
    pass

# Session expiration & idle timeout
SESSION_EXPIRE_AT_BROWSER_CLOSE = True
SESSION_COOKIE_AGE = env.int('SESSION_COOKIE_AGE', default=1800)
SESSION_SAVE_EVERY_REQUEST = True

# Security hardening for production
if not DEBUG:
    SECURE_SSL_REDIRECT = env.bool('SECURE_SSL_REDIRECT', default=True)
    SESSION_COOKIE_SECURE = env.bool('SESSION_COOKIE_SECURE', default=True)
    CSRF_COOKIE_SECURE = env.bool('CSRF_COOKIE_SECURE', default=True)
    SECURE_HSTS_SECONDS = env.int('SECURE_HSTS_SECONDS', default=31536000)
    SECURE_HSTS_INCLUDE_SUBDOMAINS = env.bool(
        'SECURE_HSTS_INCLUDE_SUBDOMAINS', default=True)
    SECURE_HSTS_PRELOAD = env.bool('SECURE_HSTS_PRELOAD', default=False)
    SECURE_PROXY_SSL_HEADER = ('HTTP_X_FORWARDED_PROTO', 'https')

# Email configuration
EMAIL_BACKEND = env(
    'EMAIL_BACKEND',
    default='django.core.mail.backends.console.EmailBackend' if DEBUG else 'django.core.mail.backends.smtp.EmailBackend'
)
EMAIL_HOST = env('EMAIL_HOST', default='localhost')
EMAIL_PORT = env.int('EMAIL_PORT', default=587)
EMAIL_HOST_USER = env('EMAIL_HOST_USER', default='')
EMAIL_HOST_PASSWORD = env('EMAIL_HOST_PASSWORD', default='')
EMAIL_USE_TLS = env.bool('EMAIL_USE_TLS', default=True)
DEFAULT_FROM_EMAIL = env('DEFAULT_FROM_EMAIL', default='noreply@example.com')

# Application and Server Logging configuration
LOGGING = {
    'version': 1,
    'disable_existing_loggers': False,
    'formatters': {
        'verbose': {
            'format': '[{asctime}] {levelname} [{name}]: {message}',
            'style': '{',
        },
    },
    'handlers': {
        'console': {
            'class': 'logging.StreamHandler',
            'formatter': 'verbose',
        },
    },
    'root': {
        'handlers': ['console'],
        'level': env('LOG_LEVEL', default='INFO'),
    },
    'loggers': {
        'django': {
            'handlers': ['console'],
            'level': 'INFO',
            'propagate': False,
        },
        'django.request': {
            'handlers': ['console'],
            'level': 'ERROR',
            'propagate': False,
        },
    },
}

# Client IP Header for reverse proxy rate-limiting (e.g. HTTP_X_FORWARDED_FOR, HTTP_CF_CONNECTING_IP)
CLIENT_IP_HEADER = env('CLIENT_IP_HEADER', default='HTTP_X_FORWARDED_FOR')

# Content Security Policy (HTTP Response Header via django-csp 4.0+)
_CDN_ORIGINS = tuple(dict.fromkeys(origin for origin in (ASSET_CDN_URL, _R2_PUBLIC_ORIGIN) if origin))
_IMG_SRC = ("'self'", "https://images.unsplash.com", "data:", *_CDN_ORIGINS)
_MEDIA_SRC = ("'self'", *_CDN_ORIGINS)
CONTENT_SECURITY_POLICY = {
    'DIRECTIVES': {
        'default-src': ("'self'",),
        'script-src': ("'self'",),
        'style-src': ("'self'", "'unsafe-inline'"),
        'font-src': ("'self'",),
        'img-src': _IMG_SRC,
        'media-src': _MEDIA_SRC,
        'frame-src': ("'self'", "https://www.google.com", "https://maps.google.com"),
        'connect-src': ("'self'",),
        'object-src': ("'none'",),
        'base-uri': ("'self'",),
        'form-action': ("'self'",),
        'frame-ancestors': ("'none'",),
    }
}

# Pluggable Gateways (OTP and Payment)
OTP_GATEWAY = env('OTP_GATEWAY', default='console')
PAYMENT_GATEWAY = env('PAYMENT_GATEWAY', default='mock')
ALLOW_MOCK_PAYMENT = env.bool('ALLOW_MOCK_PAYMENT', default=False)
DEMO_SHOW_OTP = env.bool('DEMO_SHOW_OTP', default=False)

# Speed up test password hashing
if _IS_TEST_RUN:
    PASSWORD_HASHERS = [
        'django.contrib.auth.hashers.MD5PasswordHasher',
    ]


