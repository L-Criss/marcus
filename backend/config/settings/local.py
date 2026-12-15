# backend/config/settings/local.py
from .base import *

# Forzar DEBUG local sin importar el .env si se requiere
DEBUG = True

# Añadir configuraciones específicas de desarrollo local aquí si las necesitas
# Ejemplo: Consola de logs detallada para SQL
LOGGING = {
    'version': 1,
    'disable_existing_loggers': False,
    'handlers': {
        'console': {
            'class': 'logging.StreamHandler',
        },
    },
    'root': {
        'handlers': ['console'],
        'level': 'INFO',
    },
}