from django.urls import include, path

urlpatterns = [
    path("api/v1/", include("apps.common.api.urls")),
    path("api/v1/", include("apps.identity.api.urls")),
]

handler404 = "apps.common.api.errors.handler404"
handler500 = "apps.common.api.errors.handler500"
