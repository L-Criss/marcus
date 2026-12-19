# backend/apps/business_rules_service/apps.py
from django.apps import AppConfig


class BusinessRulesServiceConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.business_rules_service"
    verbose_name = "Business Rules Service"