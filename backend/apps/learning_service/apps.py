# backend/apps/learning_service/apps.py
from django.apps import AppConfig

class LearningServiceConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'apps.learning_service'
    verbose_name = 'Continuous Learning Service'