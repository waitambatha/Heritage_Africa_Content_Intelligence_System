# Heritage Africa Django Project

Main Django project configuration implementing Heritage Africa's all-Opus architecture for customer intelligence and content analysis.

## Purpose

This is the core Django project that orchestrates all applications in the Heritage Africa Content Intelligence System. It provides centralized settings, URL routing, and application coordination for analyzing customer inquiries about African heritage tourism and wildlife travel.

## Project Structure

```
heritage_africa/
├── __init__.py          # Python package marker
├── settings.py          # Django settings and configuration
├── urls.py             # Main URL routing
├── wsgi.py             # WSGI application entry point
└── asgi.py             # ASGI application entry point (async support)
```

## Applications

### Core Applications
- **agents** - Customer inquiry analysis using EvaluationAgent
- **config** - Claude API client and configuration services
- **paa_processing** - People Also Ask question extraction and analysis
- **autocomplete** - Google autocomplete suggestion harvesting and clustering

### Django Built-in Apps
- **admin** - Django admin interface for data management
- **auth** - User authentication and permissions
- **contenttypes** - Content type framework
- **sessions** - Session management
- **messages** - Message framework
- **staticfiles** - Static file handling

### Third-Party Apps
- **rest_framework** - Django REST Framework for API endpoints
- **corsheaders** - Cross-Origin Resource Sharing support

## Configuration

### Environment Variables

**Required:**
```bash
SECRET_KEY=your-django-secret-key-here
ANTHROPIC_API_KEY=your-anthropic-api-key-here
```

**Optional:**
```bash
DEBUG=True                                    # Development mode
ALLOWED_HOSTS=localhost,127.0.0.1,yourdomain.com
DATABASE_URL=sqlite:///db.sqlite3            # Database connection
OPUS_MODEL_ID=claude-opus-4.5-20250514      # Claude model
```

### Database Configuration

**Development (SQLite):**
```python
DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.sqlite3',
        'NAME': BASE_DIR / 'db.sqlite3',
    }
}
```

**Production (PostgreSQL):**
```python
DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.postgresql',
        'NAME': config('DB_NAME'),
        'USER': config('DB_USER'),
        'PASSWORD': config('DB_PASSWORD'),
        'HOST': config('DB_HOST', default='localhost'),
        'PORT': config('DB_PORT', default='5432'),
    }
}
```

### Claude Opus Configuration

```python
# Anthropic API Configuration
ANTHROPIC_API_KEY = config('ANTHROPIC_API_KEY')

# Model Configuration
OPUS_CONFIG = {
    'model_id': config('OPUS_MODEL_ID', default='claude-opus-4.5-20250514'),
    'default_effort': 'medium',
    'max_retries': 3,
    'timeout_seconds': 120
}

# Effort Level Parameters
EFFORT_LEVELS = {
    'low': {
        'max_tokens': 2048,
        'temperature': 0.5,
        'description': 'Simple tasks, quick responses'
    },
    'medium': {
        'max_tokens': 4096,
        'temperature': 0.7,
        'description': 'Standard processing, balanced quality'
    },
    'high': {
        'max_tokens': 8192,
        'temperature': 0.7,
        'description': 'Complex reasoning, maximum quality'
    }
}
```

### REST Framework Configuration

```python
REST_FRAMEWORK = {
    'DEFAULT_PAGINATION_CLASS': 'rest_framework.pagination.PageNumberPagination',
    'PAGE_SIZE': 20,
    'DEFAULT_RENDERER_CLASSES': [
        'rest_framework.renderers.JSONRenderer',
    ],
    'DEFAULT_PARSER_CLASSES': [
        'rest_framework.parsers.JSONParser',
    ],
    'DEFAULT_AUTHENTICATION_CLASSES': [
        'rest_framework.authentication.SessionAuthentication',
    ],
    'DEFAULT_PERMISSION_CLASSES': [
        'rest_framework.permissions.IsAuthenticated',
    ],
}
```

### Logging Configuration

```python
LOGGING = {
    'version': 1,
    'disable_existing_loggers': False,
    'formatters': {
        'verbose': {
            'format': '{levelname} {asctime} {module} {process:d} {thread:d} {message}',
            'style': '{',
        },
    },
    'handlers': {
        'file': {
            'level': 'INFO',
            'class': 'logging.FileHandler',
            'filename': 'heritage_africa.log',
            'formatter': 'verbose',
        },
        'console': {
            'level': 'DEBUG',
            'class': 'logging.StreamHandler',
            'formatter': 'verbose',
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
```

## URL Routing

### Main URLs (`urls.py`)
```python
urlpatterns = [
    path('admin/', admin.site.urls),
    path('api/v1/', include('agents.urls')),
    path('api/paa/', include('paa_processing.urls')),
    path('api/autocomplete/', include('autocomplete.urls')),
]
```

### API Endpoints Overview

**Customer Analysis:**
- `POST /api/v1/analyze/` - Analyze customer question
- `GET /api/v1/inquiries/` - List customer inquiries
- `POST /api/v1/inquiries/{id}/review/` - Submit human review

**PAA Processing:**
- `POST /api/paa/extract/` - Extract PAA questions
- `POST /api/paa/analyze/` - Analyze PAA questions
- `GET /api/paa/questions/` - Query analyzed questions

**Autocomplete:**
- `POST /api/autocomplete/harvest/` - Harvest suggestions
- `POST /api/autocomplete/analyze/` - Analyze suggestions
- `GET /api/autocomplete/clusters/` - Get intent clusters

## Middleware Stack

1. **CorsMiddleware** - Handle cross-origin requests
2. **SecurityMiddleware** - Security headers and HTTPS
3. **WhiteNoiseMiddleware** - Static file serving
4. **SessionMiddleware** - Session management
5. **CommonMiddleware** - Common processing
6. **CsrfViewMiddleware** - CSRF protection
7. **AuthenticationMiddleware** - User authentication
8. **MessageMiddleware** - Message framework
9. **XFrameOptionsMiddleware** - Clickjacking protection

## Static Files

```python
STATIC_URL = '/static/'
STATIC_ROOT = BASE_DIR / 'staticfiles'
STATICFILES_STORAGE = 'whitenoise.storage.CompressedManifestStaticFilesStorage'
```

## Security Settings

### Production Security
```python
# Security settings for production
SECURE_BROWSER_XSS_FILTER = True
SECURE_CONTENT_TYPE_NOSNIFF = True
X_FRAME_OPTIONS = 'DENY'
SECURE_HSTS_SECONDS = 31536000
SECURE_HSTS_INCLUDE_SUBDOMAINS = True
SECURE_HSTS_PRELOAD = True
```

### CORS Configuration
```python
CORS_ALLOWED_ORIGINS = [
    "http://localhost:3000",  # React development
    "https://yourdomain.com",  # Production frontend
]

CORS_ALLOW_CREDENTIALS = True
```

## Deployment

### WSGI Deployment
```python
# wsgi.py
import os
from django.core.wsgi import get_wsgi_application

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'heritage_africa.settings')
application = get_wsgi_application()
```

### ASGI Deployment (for async support)
```python
# asgi.py
import os
from django.core.asgi import get_asgi_application

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'heritage_africa.settings')
application = get_asgi_application()
```

## Management Commands

### Database Setup
```bash
python manage.py migrate
python manage.py createsuperuser
```

### Development Server
```bash
python manage.py runserver
```

### Data Management
```bash
python manage.py collectstatic
python manage.py shell
python manage.py dbshell
```

## Integration Architecture

The project implements Heritage Africa's all-Opus architecture:

1. **Customer Inquiries** → EvaluationAgent (agents app)
2. **PAA Questions** → Analysis Service (paa_processing app)
3. **Autocomplete Data** → Clustering Service (autocomplete app)
4. **All AI Calls** → ClaudeClient (config app)

## Monitoring

- **Logging** - Comprehensive logging to `heritage_africa.log`
- **Admin Interface** - Django admin at `/admin/`
- **API Metrics** - Token usage and cost tracking
- **Error Handling** - Graceful fallbacks and retry logic
