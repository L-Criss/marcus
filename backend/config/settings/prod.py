# backend/config/settings/prod.py
from .base import *

# ¡CRÍTICO PARA PRODUCCIÓN INDUSTRIAL!
DEBUG = False

# Desactivar la interfaz navegable de DRF para que competidores externos no mapeen tus APIs
REST_FRAMEWORK['DEFAULT_RENDERER_CLASSES'] = [
    'rest_framework.renderers.JSONRenderer',
]

# Seguridad Avanzada de Cookies y HTTPS (Activar cuando Nginx maneje SSL/TLS con Certbot)
# SECURE_SSL_REDIRECT = True
# SESSION_COOKIE_SECURE = True
# CSRF_COOKIE_SECURE = True
# SECURE_HSTS_SECONDS = 31536000
# SECURE_HSTS_INCLUDE_SUBDOMAINS = True
# SECURE_HSTS_PRELOAD = True

# Almacenamiento seguro de archivos logs en producción
LOGGING = {
    'version': 1,
    'disable_existing_loggers': False,
    'handlers': {
        'file': {
            'level': 'ERROR',
            'class': 'logging.FileHandler',
            'filename': os.path.join(BASE_DIR, 'production_errors.log'),
        },
    },
    'loggers': {
        'django': {
            'handlers': ['file'],
            'level': 'ERROR',
            'propagate': True,
        },
    },
}