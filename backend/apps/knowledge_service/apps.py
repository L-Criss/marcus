# backend/apps/knowledge_service/apps.py
from django.apps import AppConfig

class KnowledgeServiceConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'apps.knowledge_service'
    verbose_name = 'Knowledge Graph Service'