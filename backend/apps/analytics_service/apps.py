# backend/apps/analytics_service/apps.py
from django.apps import AppConfig

class AnalyticsServiceConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'apps.analytics_service'
    verbose_name = 'Analytics Service'