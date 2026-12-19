# backend/apps/business_rules_service/urls.py
from django.urls import path
from .api import BusinessRuleListCreateAPI, BusinessRuleDetailAPI

app_name = "business_rules_service"

urlpatterns = [
    path("", BusinessRuleListCreateAPI.as_view(), name="rule-list-create"),
    path("<int:rule_id>/", BusinessRuleDetailAPI.as_view(), name="rule-detail"),
]