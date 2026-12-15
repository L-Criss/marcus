# backend/apps/catalog_service/app.py
from django.apps import AppConfig

class CatalogServiceConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'apps.catalog_service'
    verbose_name = 'Catalog Service'