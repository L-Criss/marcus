#backend/config/urls.py

"""
URL configuration for config project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/6.0/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""
# backend/config/urls.py
from django.contrib import admin
from django.urls import path, include

urlpatterns = [
    path("admin/", admin.site.urls),

    # Endpoints v1 estandarizados
    path("api/v1/catalog/", include("apps.catalog_service.urls")),
    path("api/v1/knowledge/", include("apps.knowledge_service.urls")),
    path("api/v1/intelligence/", include("apps.intelligence_service.urls")),
    path("api/v1/pricing/", include("apps.pricing_service.urls")),
    path("api/v1/learning/", include("apps.learning_service.urls")),
    path("api/v1/analytics/", include("apps.analytics_service.urls")),

    # Alias de compatibilidad hacia intelligence
    path("api/v1/search/", include(("apps.intelligence_service.urls", "intelligence_service"), namespace="search_v1_alias")),
    path("api/intelligence/", include(("apps.intelligence_service.urls", "intelligence_service"), namespace="intelligence_legacy")),
    path("api/pricing/", include(("apps.pricing_service.urls", "pricing_service"), namespace="pricing_legacy")),
    path("api/analytics/", include(("apps.analytics_service.urls", "analytics_service"), namespace="analytics_legacy")),

    #Reglas de negocio
    path("api/v1/business-rules/", include("apps.business_rules_service.urls")),
]