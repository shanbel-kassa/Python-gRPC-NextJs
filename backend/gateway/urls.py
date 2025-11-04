"""
URL configuration for gateway project.
"""
from django.contrib import admin
from django.urls import path, include
from rest_framework import permissions
from drf_yasg.views import get_schema_view
from drf_yasg import openapi
from pathlib import Path
from django.http import JsonResponse
import json

from . import views
from rest_framework.routers import DefaultRouter

# --- 1. Router Setup ---
router = DefaultRouter()
router.register(r'files', views.CsvProcessingView, basename='csv-file-processing')

# --- 2. Swagger/OpenAPI Configuration ---
schema_view = get_schema_view(
    openapi.Info(
        title="CSV Processing Gateway API",
        default_version='v1',
        description="API for high-efficiency CSV upload, background processing, and download via gRPC.",
    ),
    public=True,
    permission_classes=(permissions.AllowAny,),
)

# --- 3. Simple File-Based Job Status API ---
def job_status_view(request, job_id):
    job_path = Path('./grpc_service/storage/jobs') / f"{job_id}.json"
    if not job_path.exists():
        return JsonResponse({'detail': 'Job not found'}, status=404)
    data = json.loads(job_path.read_text())
    return JsonResponse(data, status=200)


urlpatterns = [
    path('admin/', admin.site.urls),

    # Swagger UI
    path('', schema_view.with_ui('swagger', cache_timeout=0), name='schema-swagger-ui'),

    # Main API routes
    path('api/', include(router.urls)),

    # Job Status
    path('api/jobs/<str:job_id>/', job_status_view, name='job-status'),
]
