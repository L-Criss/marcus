# backend/apps/pricing_service/apps.py
from django.apps import AppConfig

class PricingServiceConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'apps.pricing_service'
    verbose_name = 'Pricing Estimation Service'