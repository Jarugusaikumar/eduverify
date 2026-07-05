"""
Django settings for Blockchain Certificate Verification System
"""

from pathlib import Path
import os

BASE_DIR = Path(__file__).resolve().parent.parent

SECRET_KEY = 'django-insecure-blockchain-cert-secret-key-change-in-production'

DEBUG = True

ALLOWED_HOSTS = ['*']

INSTALLED_APPS = [
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
    'certificates',
]

MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
]

ROOT_URLCONF = 'blockchain_cert_project.urls'

TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [],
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

WSGI_APPLICATION = 'blockchain_cert_project.wsgi.application'

# ─────────────────────────────────────────────
# DATABASE — SQLite (for development)
# ─────────────────────────────────────────────
DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.sqlite3',
        'NAME': BASE_DIR / 'db.sqlite3',
    }
}

AUTH_PASSWORD_VALIDATORS = [
    {'NAME': 'django.contrib.auth.password_validation.UserAttributeSimilarityValidator'},
    {'NAME': 'django.contrib.auth.password_validation.MinimumLengthValidator'},
    {'NAME': 'django.contrib.auth.password_validation.CommonPasswordValidator'},
    {'NAME': 'django.contrib.auth.password_validation.NumericPasswordValidator'},
]

LANGUAGE_CODE = 'en-us'
TIME_ZONE = 'UTC'
USE_I18N = True
USE_TZ = True

STATIC_URL = '/static/'
MEDIA_URL  = '/media/'

# MEDIA_ROOT: where uploaded certificate files are stored on disk
# This creates a 'media' folder inside your project folder automatically
MEDIA_ROOT = os.path.join(BASE_DIR, 'media')

# Make sure the media/certificates folder exists
import os as _os
_os.makedirs(os.path.join(BASE_DIR, 'media', 'certificates'), exist_ok=True)

DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'

# ─────────────────────────────────────────────
# EMAIL SETTINGS — Gmail SMTP
# ─────────────────────────────────────────────
# STEP 1: Replace with your Gmail address
# STEP 2: Use Gmail App Password (NOT your normal password)
#   → Gmail → Settings → Security → 2-Step Verification → App Passwords
#   → Generate App Password for "Mail" → copy 16-char password here
EMAIL_BACKEND      = 'django.core.mail.backends.smtp.EmailBackend'
EMAIL_HOST         = 'smtp.gmail.com'
EMAIL_PORT         = 587
EMAIL_USE_TLS      = True
EMAIL_HOST_USER    = 'your_gmail@gmail.com'     # ← CHANGE THIS
EMAIL_HOST_PASSWORD = 'xxxx xxxx xxxx xxxx'     # ← 16-char App Password

# OTP expires after 10 minutes (seconds)
OTP_EXPIRY_SECONDS = 600

LOGIN_URL = '/'

# Allow mobile devices on local network to access the server
# Add your computer's local IP here, e.g. http://192.168.1.5:8000
CSRF_TRUSTED_ORIGINS = [
    'http://127.0.0.1:8000',
    'http://localhost:8000',
    # Add your LAN IP below (find it with ipconfig on Windows):
    # 'http://192.168.1.5:8000',
]
