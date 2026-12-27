from django.urls import path

from .views import CenterView, PreferenceView

urlpatterns = [
    path("me/notifications/preferences", PreferenceView.as_view()),
    path("me/notifications", CenterView.as_view()),
]
