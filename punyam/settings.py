from pathlib import Path
from decouple import config


# ============================================================
# BASE DIRECTORY
# ============================================================

BASE_DIR = Path(__file__).resolve().parent.parent


# ============================================================
# SECURITY
# ============================================================

SECRET_KEY = config(
    'SECRET_KEY',
    default='django-insecure-your-secret-key-here-change-in-production'
)

DEBUG = config(
    'DEBUG',
    default=False,

    cast=bool
)

ALLOWED_HOSTS = [
    'localhost',
    '127.0.0.1',
    'punyam.pythonanywhere.com',
]


# ============================================================
# CUSTOM USER MODEL
# ============================================================

AUTH_USER_MODEL = 'api.CustomUser'


# ============================================================
# APPLICATIONS
# ============================================================

INSTALLED_APPS = [
    # Django
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',

    # Third-party
    'rest_framework',
    'corsheaders',
    'django_filters',

    # Local
    'api',
]


# ============================================================
# MIDDLEWARE
# ============================================================

MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware',

    'django.contrib.sessions.middleware.SessionMiddleware',

    'corsheaders.middleware.CorsMiddleware',

    'django.middleware.common.CommonMiddleware',

    'django.middleware.csrf.CsrfViewMiddleware',

    'django.contrib.auth.middleware.AuthenticationMiddleware',

    'django.contrib.messages.middleware.MessageMiddleware',

    'django.middleware.clickjacking.XFrameOptionsMiddleware',
]


# ============================================================
# URL CONFIGURATION
# ============================================================

ROOT_URLCONF = 'punyam.urls'


# ============================================================
# TEMPLATES
# ============================================================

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
            ],
        },
    },
]


# ============================================================
# WSGI
# ============================================================

WSGI_APPLICATION = 'punyam.wsgi.application'


# ============================================================
# DATABASE
# ============================================================

DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.sqlite3',
        'NAME': BASE_DIR / 'db.sqlite3',
    }
}


# ============================================================
# PASSWORD VALIDATION
# ============================================================

AUTH_PASSWORD_VALIDATORS = [
    {
        'NAME': (
            'django.contrib.auth.password_validation.'
            'UserAttributeSimilarityValidator'
        ),
    },

    {
        'NAME': (
            'django.contrib.auth.password_validation.'
            'MinimumLengthValidator'
        ),
    },

    {
        'NAME': (
            'django.contrib.auth.password_validation.'
            'CommonPasswordValidator'
        ),
    },

    {
        'NAME': (
            'django.contrib.auth.password_validation.'
            'NumericPasswordValidator'
        ),
    },
]


# ============================================================
# INTERNATIONALIZATION
# ============================================================

LANGUAGE_CODE = 'en-us'

TIME_ZONE = 'Asia/Kolkata'


USE_I18N = True

USE_TZ = True


# ============================================================
# STATIC FILES
# ============================================================

STATICFILES_DIRS = [
    BASE_DIR / 'static',
]

STATIC_URL = '/static/'

STATIC_ROOT = BASE_DIR / 'staticfiles'


# ============================================================
# MEDIA FILES
# ============================================================

MEDIA_URL = '/media/'

MEDIA_ROOT = BASE_DIR / 'media'


# ============================================================
# DEFAULT PRIMARY KEY
# ============================================================

DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'


# ============================================================
# DJANGO REST FRAMEWORK
# ============================================================

REST_FRAMEWORK = {

    'DEFAULT_AUTHENTICATION_CLASSES': [
        'rest_framework_simplejwt.authentication.JWTAuthentication',
        'rest_framework.authentication.SessionAuthentication',
        'rest_framework.authentication.BasicAuthentication',
    ],

    'DEFAULT_PERMISSION_CLASSES': [
        'rest_framework.permissions.IsAuthenticatedOrReadOnly',
    ],

    'DEFAULT_PAGINATION_CLASS': (
        'rest_framework.pagination.PageNumberPagination'
    ),

    'PAGE_SIZE': 10,

    'DEFAULT_FILTER_BACKENDS': [
        'django_filters.rest_framework.DjangoFilterBackend',
    ],

    'EXCEPTION_HANDLER': 'api.exceptions.custom_exception_handler',

}


# ============================================================
# CORS
# ============================================================

CORS_ALLOWED_ORIGINS = [
    'http://localhost:3000',
    'http://127.0.0.1:3000',
    'https://punyam.com',
    'https://www.punyam.com',
    'https://punyam.store',
    'https://www.punyam.store',
]

CORS_ALLOW_CREDENTIALS = True


# ============================================================
# CSRF
# ============================================================

CSRF_TRUSTED_ORIGINS = [
    'https://punyam.pythonanywhere.com',
    'https://punyam.store',
    'https://www.punyam.store',
]


# ============================================================
# SECURITY SETTINGS
# ============================================================

# For local development you can keep these disabled.

# SECURE_SSL_REDIRECT = True
# SESSION_COOKIE_SECURE = True
# CSRF_COOKIE_SECURE = True


# ============================================================
# INTERNAL BOOKING NOTIFICATION API
# ============================================================

BOOKING_NOTIFICATION_API_KEY = config(
    'BOOKING_NOTIFICATION_API_KEY',
    default=''
)


# ============================================================
# META WHATSAPP CLOUD API
# ============================================================

WHATSAPP_ACCESS_TOKEN = config('WHATSAPP_ACCESS_TOKEN', default='').strip()
WHATSAPP_PHONE_NUMBER_ID = config('WHATSAPP_PHONE_NUMBER_ID', default='').strip()
WHATSAPP_BUSINESS_ACCOUNT_ID = config('WHATSAPP_BUSINESS_ACCOUNT_ID', default='').strip()
WHATSAPP_API_VERSION = config('WHATSAPP_API_VERSION', default='v25.0').strip() or 'v25.0'
WHATSAPP_CONFIRMATION_TEMPLATE = config('WHATSAPP_CONFIRMATION_TEMPLATE', default='').strip()
WHATSAPP_REMINDER_TEMPLATE = config('WHATSAPP_REMINDER_TEMPLATE', default='').strip()
WHATSAPP_TEMPLATE_LANG = config('WHATSAPP_TEMPLATE_LANG', default='en').strip() or 'en'
WHATSAPP_CLOUD_API_CONFIGURED = bool(
    WHATSAPP_ACCESS_TOKEN and WHATSAPP_PHONE_NUMBER_ID
)


# ============================================================
# EMAIL (SMTP FOR BOOKING CONFIRMATION)
# ============================================================

EMAIL_BACKEND = config(
    'EMAIL_BACKEND',
    default='django.core.mail.backends.smtp.EmailBackend',
).strip()
EMAIL_HOST = config('EMAIL_HOST', default='smtp.gmail.com').strip()
EMAIL_PORT = config('EMAIL_PORT', default=587, cast=int)
EMAIL_USE_TLS = config('EMAIL_USE_TLS', default=True, cast=bool)
EMAIL_USE_SSL = config('EMAIL_USE_SSL', default=False, cast=bool)
EMAIL_HOST_USER = config('EMAIL_HOST_USER', default='').strip()
EMAIL_HOST_PASSWORD = config('EMAIL_HOST_PASSWORD', default='').strip()
EMAIL_TIMEOUT = config('EMAIL_TIMEOUT', default=10, cast=int)
DEFAULT_FROM_EMAIL = (
    config('DEFAULT_FROM_EMAIL', default='').strip()
    or (f"Punyam <{EMAIL_HOST_USER}>" if EMAIL_HOST_USER else 'noreply@punyam.store')
)


# ============================================================
# RAZORPAY PAYMENT GATEWAY
# ============================================================

RAZORPAY_KEY_ID = (
    config('RAZORPAY_KEY_ID', default='').strip()
    or config('NEXT_PUBLIC_RAZORPAY_KEY_ID', default='').strip()
)
NEXT_PUBLIC_RAZORPAY_KEY_ID = (
    config('NEXT_PUBLIC_RAZORPAY_KEY_ID', default='').strip()
    or RAZORPAY_KEY_ID
)
RAZORPAY_KEY_SECRET = config('RAZORPAY_KEY_SECRET', default='').strip()
RAZORPAY_WEBHOOK_SECRET = config('RAZORPAY_WEBHOOK_SECRET', default='').strip()


# ============================================================
# TEMPORARY BOOKING WITHOUT PAYMENT FLAG
# ============================================================

BOOKING_WITHOUT_PAYMENT = config(
    'BOOKING_WITHOUT_PAYMENT',
    default=False,
    cast=bool
)


# ============================================================
# PRODUCTION SETTINGS
# ============================================================

# When your website is working correctly on PythonAnywhere,
# change DEBUG to False in your .env file:
#
# DEBUG=False
#
# Do NOT use DEBUG=True on a production website.