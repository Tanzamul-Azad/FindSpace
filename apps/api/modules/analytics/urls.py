from django.urls import path

from .insights import OwnerPerformance, ViewListing
from .views import OverviewView, PilotView

urlpatterns = [
    path("listings/<slug:public_id>/impression", ViewListing.as_view(), name="listing-view"),
    path("me/performance", OwnerPerformance.as_view(), name="owner-performance"),
    path("staff/pilot", PilotView.as_view(), name="staff-pilot"),
    path("staff/overview", OverviewView.as_view(), name="staff-overview"),
]
