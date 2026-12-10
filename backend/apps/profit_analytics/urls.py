"""Profit analytics URL routes."""

from django.urls import path
from .views import ProfitSummaryView, WhatIfScenarioView

urlpatterns = [
    path("summary/", ProfitSummaryView.as_view(), name="profit-summary"),
    path("what-if/", WhatIfScenarioView.as_view(), name="profit-what-if"),
]
