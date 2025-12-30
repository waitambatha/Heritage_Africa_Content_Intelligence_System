import os
from pathlib import Path
from decouple import config

# AWS Secrets Manager integration
try:
    from aws_secrets import load_secrets
    load_secrets()
except ImportError:
    pass

# Build paths inside the project like this: BASE_DIR / 'subdir'.
BASE_DIR = Path(__file__).resolve().parent.parent

# SECURITY WARNING: keep the secret key used in production secret!
SECRET_KEY = config('SECRET_KEY', default='django-insecure-change-me-in-production')

# SECURITY WARNING: don't run with debug turned on in production!
DEBUG = config('DEBUG', default=True, cast=bool)

ALLOWED_HOSTS = config('ALLOWED_HOSTS', default='localhost,127.0.0.1').split(',')

# Application definition
DJANGO_APPS = [
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
]

THIRD_PARTY_APPS = [
    'rest_framework',
    'corsheaders',
    'drf_yasg',
]

LOCAL_APPS = [
    'agents',
    'config',
    'paa_processing',
    'autocomplete',
    'travel_advisor',
    'content_production',
    'customer_profiles',
]

INSTALLED_APPS = DJANGO_APPS + THIRD_PARTY_APPS + LOCAL_APPS

MIDDLEWARE = [
    'corsheaders.middleware.CorsMiddleware',
    'django.middleware.security.SecurityMiddleware',
    'whitenoise.middleware.WhiteNoiseMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
]

ROOT_URLCONF = 'heritage_africa.urls'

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

WSGI_APPLICATION = 'heritage_africa.wsgi.application'

# Database
DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.postgresql',
        'NAME': config('DB_NAME'),
        'USER': config('DB_USER'),
        'PASSWORD': config('DB_PASSWORD'),
        'HOST': config('DB_HOST'),
        'PORT': config('DB_PORT'),
        'OPTIONS': {
            'sslmode': 'require',
            'options': '-c search_path=heritage_africa,public'
        },
    }
}

# Password validation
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

# Internationalization
LANGUAGE_CODE = 'en-us'
TIME_ZONE = 'UTC'
USE_I18N = True
USE_TZ = True

# Static files (CSS, JavaScript, Images)
STATIC_URL = '/static/'
STATIC_ROOT = BASE_DIR / 'staticfiles'

# Default primary key field type
DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'

# Django REST Framework
REST_FRAMEWORK = {
    'DEFAULT_AUTHENTICATION_CLASSES': [
        'rest_framework.authentication.SessionAuthentication',
    ],
    'DEFAULT_PERMISSION_CLASSES': [
        'rest_framework.permissions.AllowAny',
    ],
    'DEFAULT_RENDERER_CLASSES': [
        'rest_framework.renderers.JSONRenderer',
    ],
    'DEFAULT_PAGINATION_CLASS': 'rest_framework.pagination.PageNumberPagination',
    'PAGE_SIZE': 20
}

# CORS settings
CORS_ALLOWED_ORIGINS = [
    "http://localhost:3000",
    "http://127.0.0.1:3000",
]

# Heritage Africa Configuration
ANTHROPIC_API_KEY = config('ANTHROPIC_API_KEY')
REDIS_URL = config('REDIS_URL', default='redis://localhost:6379/0')
WEAVIATE_URL = config('WEAVIATE_URL', default='http://localhost:8080')
WEAVIATE_API_KEY = config('WEAVIATE_API_KEY', default='')
OPENAI_API_KEY = config('OPENAI_APIKEY', default='')

# DataForSEO Configuration
API_TOKEN_DATAFORSEO = config('API_TOKEN_DATAFORSEO', default='')
API_USER_DATAFORSEO = config('API_USER_DATAFORSEO', default='')
API_PASSWORD_DATAFORSEO = config('API_PASSWORD_DATAFORSEO', default='')

# Model Configuration - All-Opus 4.5 Architecture
OPUS_CONFIG = {
    'model_id': config('OPUS_MODEL_ID', default='claude-opus-4-5-20251101'),
    'input_cost_per_million': 5.0,  # Opus 4.5 pricing from your docs
    'output_cost_per_million': 25.0,
    'max_tokens': 8000,
    'context_window': 200000
}

# Effort Level Configuration
EFFORT_LEVELS = {
    'evaluation': {
        'default': 'medium',
        'high_complexity_threshold': 0.7
    },
    'travel_advisor': {
        'default': 'medium'
    },
    'writer': {
        'default': 'medium',
        'mega_article': 'high',
        'strategic_content': 'high'
    },
    'review_explainer': {
        'default': 'low'
    }
}

# Effort to API Parameters Mapping
EFFORT_TO_API_PARAMS = {
    'low': {'max_tokens': 2048, 'temperature': 0.5},
    'medium': {'max_tokens': 4096, 'temperature': 0.7},
    'high': {'max_tokens': 8192, 'temperature': 0.7}
}

# Fallback Configuration
FALLBACK_CONFIG = {
    'primary_model': 'claude-opus-4-5-20251101',
    'on_api_error': 'queue_for_retry',
    'on_rate_limit': 'queue_with_backoff',
    'on_timeout': 'queue_for_retry',
    'on_extended_outage': 'alert_and_queue',
    'max_retries': 3,
    'retry_delays_seconds': [5, 30, 120],
    'extended_outage_threshold_minutes': 15,
    'queue_ttl_hours': 24,
    'priority_during_outage': 'customer_interactions_first'
}

# Logging
LOGGING = {
    'version': 1,
    'disable_existing_loggers': False,
    'handlers': {
        'file': {
            'level': 'INFO',
            'class': 'logging.FileHandler',
            'filename': BASE_DIR / 'heritage_africa.log',
        },
        'console': {
            'level': 'DEBUG',
            'class': 'logging.StreamHandler',
        },
    },
    'loggers': {
        'heritage_africa': {
            'handlers': ['file', 'console'],
            'level': 'INFO',
            'propagate': True,
        },
    },
}
