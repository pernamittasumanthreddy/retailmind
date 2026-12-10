"""Forecasting and dataset URL routes."""

from django.urls import include, path
from rest_framework.routers import DefaultRouter
from .views import (
    ForecastSummaryView,
    GenerateForecastView,
    MLModelVersionViewSet,
    SeasonalAnalysisView,
    TrainForecastModelsView,
    UploadedDatasetViewSet,
)

router = DefaultRouter()
router.register("datasets", UploadedDatasetViewSet, basename="uploaded-dataset")
router.register("models", MLModelVersionViewSet, basename="ml-model")

urlpatterns = [
    path("train/", TrainForecastModelsView.as_view(), name="forecast-train"),
    path("predict/", GenerateForecastView.as_view(), name="forecast-predict"),
    path("summary/", ForecastSummaryView.as_view(), name="forecast-summary"),
    path("seasonal-analysis/", SeasonalAnalysisView.as_view(), name="seasonal-analysis"),
    path("", include(router.urls)),
]
