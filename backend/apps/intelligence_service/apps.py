# backend/apps/intelligence_service/apps.py
from django.apps import AppConfig

class IntelligenceServiceConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'apps.intelligence_service'
    verbose_name = 'Intelligence Machine Learning Service'