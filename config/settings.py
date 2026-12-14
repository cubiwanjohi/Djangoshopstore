
from pathlib import Path
import os

from dotenv import load_dotenv
import dj_database_url

# ============================================================
# BASE DIRECTORY
# ============================================================

BASE_DIR = Path(__file__).resolve().parent.parent

# ============================================================
# ENVIRONMENT VARIABLES
# ============================================================

# Load variables from the .env file
# located in the project root.
load_dotenv(BASE_DIR / ".env")

# ============================================================
# SECURITY
# ============================================================

SECRET_KEY = os.environ.get("SECRET_KEY")

if not SECRET_KEY:
    raise RuntimeError(
        "SECRET_KEY is not set. "
        "Add SECRET_KEY to your .env file."
    )

# ============================================================
# DEBUG
# ============================================================

DEBUG = os.environ.get(
    "DEBUG",
    "False"
).lower() == "true"

# ============================================================
# ALLOWED HOSTS
# ============================================================

ALLOWED_HOSTS = [
    host.strip()
    for host in os.environ.get(
        "ALLOWED_HOSTS",
        "127.0.0.1,localhost"
    ).split(",")
    if host.strip()
]

# ============================================================
# PRODUCTION SECURITY
# ============================================================

# Railway runs Django behind an HTTPS reverse proxy.
SECURE_PROXY_SSL_HEADER = (
    "HTTP_X_FORWARDED_PROTO",
    "https",
)

# Enable these through environment variables in production.
SECURE_SSL_REDIRECT = os.environ.get(
    "SECURE_SSL_REDIRECT",
    "False"
).lower() == "true"

SESSION_COOKIE_SECURE = os.environ.get(
    "SESSION_COOKIE_SECURE",
    "False"
).lower() == "true"

CSRF_COOKIE_SECURE = os.environ.get(
    "CSRF_COOKIE_SECURE",
    "False"
).lower() == "true"

# Trusted HTTPS origins, separated by commas.
CSRF_TRUSTED_ORIGINS = [
    origin.strip()
    for origin in os.environ.get(
        "CSRF_TRUSTED_ORIGINS",
        ""
    ).split(",")
    if origin.strip()
]

# ============================================================
# APPLICATIONS
# ============================================================

INSTALLED_APPS = [
    # Django applications
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",

    # ShopStore applications
    "store",
    "customers.apps.CustomersConfig",
    "orders.apps.OrdersConfig",
    "payments.apps.PaymentsConfig",
    "inventory.apps.InventoryConfig",
    "suppliers.apps.SuppliersConfig",
    "procurement.apps.ProcurementConfig",
    "erp.apps.ErpConfig",
    "notifications.apps.NotificationsConfig",
    "reviews.apps.ReviewsConfig",

]

# ============================================================
# MIDDLEWARE
# ============================================================

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "whitenoise.middleware.WhiteNoiseMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

# ============================================================
# URL CONFIGURATION
# ============================================================

ROOT_URLCONF = "config.urls"

# ============================================================
# TEMPLATES
# ============================================================
 
TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
                "store.context_processors.cart_summary",
            ],
        },
    },
]
# ============================================================
# WSGI
# ============================================================

WSGI_APPLICATION = "config.wsgi.application"

# ============================================================
# DATABASE CONFIGURATION
# ============================================================

USE_SQLITE = os.environ.get(
    "USE_SQLITE",
    "True"
).lower() == "true"

DATABASE_URL = os.environ.get("DATABASE_URL")

if USE_SQLITE:

    DATABASES = {
        "default": {
            "ENGINE": "django.db.backends.sqlite3",
            "NAME": BASE_DIR / "db.sqlite3",
        }
    }

elif DATABASE_URL:

    # Railway PostgreSQL
    DATABASES = {
        "default": dj_database_url.parse(
            DATABASE_URL,
            conn_max_age=600,
            ssl_require=True,
        )
    }

else:

    # Local Docker PostgreSQL
    DATABASES = {
        "default": {
            "ENGINE": "django.db.backends.postgresql",
            "NAME": os.environ.get("POSTGRES_DB", "shopdb"),
            "USER": os.environ.get("POSTGRES_USER", "shopuser"),
            "PASSWORD": os.environ.get("POSTGRES_PASSWORD", "shoppass"),
            "HOST": os.environ.get("POSTGRES_HOST", "db"),
            "PORT": os.environ.get("POSTGRES_PORT", "5432"),
        }
    }

# ============================================================
# PASSWORD VALIDATION
# ============================================================

AUTH_PASSWORD_VALIDATORS = [
    {
        "NAME":
            "django.contrib.auth.password_validation."
            "UserAttributeSimilarityValidator",
    },
    {
        "NAME":
            "django.contrib.auth.password_validation."
            "MinimumLengthValidator",
    },
    {
        "NAME":
            "django.contrib.auth.password_validation."
            "CommonPasswordValidator",
    },
    {
        "NAME":
            "django.contrib.auth.password_validation."
            "NumericPasswordValidator",
    },
]


# ============================================================
# INTERNATIONALIZATION
# ============================================================

LANGUAGE_CODE = "en-us"

TIME_ZONE = "UTC"

USE_I18N = True

USE_TZ = True

# ============================================================
# STATIC FILES
# ============================================================

STATIC_URL = "/static/"
STATIC_ROOT = BASE_DIR / "staticfiles"

# WhiteNoise static files and uploaded media storage
STORAGES = {
    "default": {
        "BACKEND": "config.cloudinary_storage.CloudinaryMediaStorage",
    },
    "staticfiles": {
        "BACKEND": (
            "whitenoise.storage."
            "CompressedManifestStaticFilesStorage"
        ),
    },
}

# ============================================================
# MEDIA FILES
# ============================================================

MEDIA_URL = "/media/"

MEDIA_ROOT = BASE_DIR / "media"

# ============================================================
# M-PESA / SAFARICOM DARAJA
# ============================================================

# These values come from the .env file.
# Never put your real credentials directly in this file.

MPESA_CONSUMER_KEY = os.environ.get(
    "MPESA_CONSUMER_KEY"
)

MPESA_CONSUMER_SECRET = os.environ.get(
    "MPESA_CONSUMER_SECRET"
)

MPESA_SHORTCODE = os.environ.get(
    "MPESA_SHORTCODE",
    "174379"
)

MPESA_PASSKEY = os.environ.get(
    "MPESA_PASSKEY"
)

MPESA_CALLBACK_URL = os.environ.get(
    "MPESA_CALLBACK_URL"
)

# Safaricom Daraja sandbox
MPESA_BASE_URL = os.environ.get(
    "MPESA_BASE_URL",
    "https://sandbox.safaricom.co.ke"
)

# ============================================================
# EMAIL CONFIGURATION
# ============================================================

EMAIL_BACKEND = os.environ.get(
    "EMAIL_BACKEND",
    "django.core.mail.backends.console.EmailBackend"
)

EMAIL_HOST = os.environ.get("EMAIL_HOST", "")
EMAIL_PORT = int(os.environ.get("EMAIL_PORT", "587"))

EMAIL_USE_TLS = os.environ.get(
    "EMAIL_USE_TLS",
    "True"
).lower() == "true"

EMAIL_USE_SSL = os.environ.get(
    "EMAIL_USE_SSL",
    "False"
).lower() == "true"

EMAIL_HOST_USER = os.environ.get("EMAIL_HOST_USER", "")
EMAIL_HOST_PASSWORD = os.environ.get("EMAIL_HOST_PASSWORD", "")

DEFAULT_FROM_EMAIL = os.environ.get(
    "DEFAULT_FROM_EMAIL",
    "ShopStore <petercubi01@gmail.com>"
)

SERVER_EMAIL = DEFAULT_FROM_EMAIL

# ============================================================
# DEFAULT PRIMARY KEY
# ============================================================

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

# Customer authentication URLs
LOGIN_URL = "customers:customer_login"
LOGIN_REDIRECT_URL = "customers:customer_dashboard"
LOGOUT_REDIRECT_URL = "customers:customer_login"