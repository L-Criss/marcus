# backend/config/settings/base.py
import os
from pathlib import Path
import environ

BASE_DIR = Path(__file__).resolve().parent.parent.parent

env = environ.Env()
environ.Env.read_env(os.path.join(BASE_DIR, '.env'))

SECRET_KEY = env('SECRET_KEY', default='django-insecure-default')
DEBUG = env.bool('DEBUG', default=False)
ALLOWED_HOSTS = env.list('ALLOWED_HOSTS', default=['localhost', '127.0.0.1'])

INSTALLED_APPS = [
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
    'django.contrib.postgres',

    # Librerías de Terceros
    'rest_framework',
    'corsheaders',

    # Dominios del Monolito Modular MARCUS
    'apps.knowledge_service',
    'apps.catalog_service',
    'apps.intelligence_service',
    'apps.pricing_service',
    'apps.analytics_service',
    'apps.learning_service',

    #Reglas de negocio
    'apps.business_rules_service',
]

MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware',
    'corsheaders.middleware.CorsMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
]

ROOT_URLCONF = 'config.urls'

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

WSGI_APPLICATION = 'config.wsgi.application'
ASGI_APPLICATION = 'config.asgi.application'

DATABASES = {
    'default': env.db('DATABASE_URL', default='postgres://postgres:postgres@localhost:5432/marcus_db')
}

CACHES = {
    'default': {
        'BACKEND': 'django_redis.cache.RedisCache',
        'LOCATION': env('REDIS_URL', default='redis://localhost:6379/1'),
        'OPTIONS': {
            'CLIENT_CLASS': 'django_redis.client.DefaultClient',
        },
        'KEY_PREFIX': 'marcus',
    }
}

AUTH_PASSWORD_VALIDATORS = [
    {'NAME': 'django.contrib.auth.password_validation.UserAttributeSimilarityValidator'},
    {'NAME': 'django.contrib.auth.password_validation.MinimumLengthValidator'},
    {'NAME': 'django.contrib.auth.password_validation.CommonPasswordValidator'},
    {'NAME': 'django.contrib.auth.password_validation.NumericPasswordValidator'},
]

LANGUAGE_CODE = 'es-co'
TIME_ZONE = 'America/Bogota'
USE_I18N = True
USE_TZ = True

STATIC_URL = 'static/'
STATIC_ROOT = os.path.join(BASE_DIR, 'staticfiles')
MEDIA_URL = 'media/'
MEDIA_ROOT = os.path.join(BASE_DIR, 'media')

DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'

REST_FRAMEWORK = {
    'DEFAULT_RENDERER_CLASSES': [
        'rest_framework.renderers.JSONRenderer',
        'rest_framework.renderers.BrowsableAPIRenderer',
    ],
    'EXCEPTION_HANDLER': 'shared.exception_handler.marcus_exception_handler',
}

# Configuración de Motores de Inteligencia Artificial
OLLAMA_API_URL = env('OLLAMA_API_URL', default='http://localhost:11434/api/generate')
OLLAMA_MODEL_NAME = env('OLLAMA_MODEL_NAME', default='qwen2.5:3b-industrial')
BGE_M3_API_URL = env('BGE_M3_API_URL', default='http://localhost:8080/embed')
BGE_RERANKER_API_URL = env('BGE_RERANKER_API_URL', default='http://localhost:8081/rerank')
GLINER_API_URL = env('GLINER_API_URL', default='http://localhost:8082/extract')

ML_HTTP_TIMEOUT_SECONDS = env.int('ML_HTTP_TIMEOUT_SECONDS', default=10)
ML_BATCH_TIMEOUT_SECONDS = env.int('ML_BATCH_TIMEOUT_SECONDS', default=45)

# --- Configuración LLM (Ollama / Qwen) ---
OLLAMA_NUM_CTX = env.int("OLLAMA_NUM_CTX", default=2048)
OLLAMA_NUM_PREDICT = env.int("OLLAMA_NUM_PREDICT", default=256)
OLLAMA_KEEP_ALIVE = env.str("OLLAMA_KEEP_ALIVE", default="15m")
OLLAMA_TEMPERATURE = env.float("OLLAMA_TEMPERATURE", default=0.0)

# --- Umbrales de decisión diferenciados por estrategia ---
MATCH_SCORE_THRESHOLDS = {
    "funnel_hybrid": env.float("THRESHOLD_FUNNEL_HYBRID", default=0.72),
    "qwen_direct": env.float("THRESHOLD_QWEN_DIRECT", default=0.65),
}

# variables de celery
CELERY_BROKER_URL = env("CELERY_BROKER_URL", default=env("REDIS_URL", default="redis://localhost:6379/1"))
CELERY_RESULT_BACKEND = CELERY_BROKER_URL
CELERY_ACCEPT_CONTENT = ["json"]
CELERY_TASK_SERIALIZER = "json"
CELERY_RESULT_SERIALIZER = "json"
CELERY_TIMEZONE = TIME_ZONE

BOM_ASYNC_THRESHOLD = env.int("BOM_ASYNC_THRESHOLD", default=5)