"""Root URL configuration.

Canonical API routes live under /api/v1/. Each business module owns its own
`urls.py`, which is included here under a module prefix.
"""

from django.conf import settings
from django.contrib import admin
from django.urls import include, path
from drf_spectacular.views import SpectacularAPIView, SpectacularSwaggerView

from config.health import HealthCheckView
from modules.authentication.urls import auth_patterns
from shared.constants import API_PREFIX

api_v1_patterns = [
    path("health/", HealthCheckView.as_view(), name="health"),
    path("auth/", include("modules.authentication.urls")),
    path("profiles/", include("modules.authentication.profile_urls")),
]

if settings.API_DOCS_ENABLED:
    api_v1_patterns += [
        path("schema/", SpectacularAPIView.as_view(), name="schema"),
        path("docs/", SpectacularSwaggerView.as_view(url_name="v1:schema"), name="swagger-ui"),
    ]

urlpatterns = [
    path("api/auth/", include((auth_patterns, "auth"))),
    path("api/profiles/", include("modules.authentication.profile_urls")),
    path("api/users/", include("modules.authentication.user_urls")),
    path("admin/", admin.site.urls),
    path(API_PREFIX, include((api_v1_patterns, "api"), namespace="v1")),
]

handler404 = "config.health.json_not_found"
handler500 = "config.health.json_server_error"
