# apps/search_service/apps.py
from django.apps import AppConfig

class SearchServiceConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'apps.search_service'
    verbose_name = 'Search & Matching Service'