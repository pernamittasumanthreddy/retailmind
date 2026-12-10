"""Reports URL routes."""

from django.urls import path
from .views import ReportExportView, ReportPreviewView

urlpatterns = [
    path("preview/", ReportPreviewView.as_view(), name="report-preview"),
    path("export/", ReportExportView.as_view(), name="report-export"),
]
