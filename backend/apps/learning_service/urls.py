# backend/apps/learning_service/urls.py
from django.urls import path
from .api import (
    UserFeedbackAPI,
    TriggerDatasetCompilationAPI,
    DiscoverCategoriesAPI,
    ApproveCategoryProposalAPI,
)

app_name = "learning_service"

urlpatterns = [
    path("feedback/", UserFeedbackAPI.as_view(), name="submit-feedback"),
    path("dataset/compile/", TriggerDatasetCompilationAPI.as_view(), name="compile-dataset"),
    path("taxonomy/discover/", DiscoverCategoriesAPI.as_view(), name="discover-categories"),
    path("taxonomy/approve/", ApproveCategoryProposalAPI.as_view(), name="approve-category"),
]