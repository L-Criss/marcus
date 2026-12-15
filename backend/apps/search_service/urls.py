#apps/search_service/urls.py
from django.urls import path
from .api import SingleSearchAPI, BulkBOMSearchAPI

app_name = "search_service"

urlpatterns = [
    path("single/", SingleSearchAPI.as_view(), name="search-single"),
    path("bulk-excel/", BulkBOMSearchAPI.as_view(), name="search-bulk-excel"),
]