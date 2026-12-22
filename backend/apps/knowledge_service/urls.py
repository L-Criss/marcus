# backend/apps/knowledge_service/urls.py
from django.urls import path
from .api import CategoryListCreateAPI, SynonymCreateAPI

app_name = "knowledge_service"

urlpatterns = [
    path("categories/", CategoryListCreateAPI.as_view(), name="category-list-create"),
    path("synonyms/", SynonymCreateAPI.as_view(), name="synonym-create"),
]