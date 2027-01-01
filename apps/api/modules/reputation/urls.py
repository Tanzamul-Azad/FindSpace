from django.urls import path

from .needs_views import (
    HousingDemandView,
    HousingNeedView,
    HousingPortfolioView,
    HousingWithdrawalView,
)
from .staff_views import StaffStoriesView, StaffStoryDecisionView
from .views import OwnStoryView, StoriesView

urlpatterns = [
    path("me/housing-portfolio", HousingPortfolioView.as_view(), name="housing-portfolio"),
    path("me/housing-need", HousingNeedView.as_view(), name="housing-need"),
    path("me/housing-need/withdraw", HousingWithdrawalView.as_view(), name="housing-withdraw"),
    path("me/housing-demand/<slug:listing>", HousingDemandView.as_view(), name="housing-demand"),
    path("staff/stories", StaffStoriesView.as_view(), name="staff-stories"),
    path(
        "staff/stories/<int:story>/decision", StaffStoryDecisionView.as_view(), name="staff-story"
    ),
    path("stories", StoriesView.as_view(), name="stories"),
    path("me/story", OwnStoryView.as_view(), name="own-story"),
]
