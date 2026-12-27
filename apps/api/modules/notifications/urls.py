from django.urls import path

from .views import CenterView

urlpatterns = [path("me/notifications", CenterView.as_view())]
