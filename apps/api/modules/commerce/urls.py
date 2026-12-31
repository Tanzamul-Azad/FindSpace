from django.urls import path

from .views import (
    BookView,
    BoostView,
    CheckoutView,
    ExportView,
    InterestView,
    PayBoostView,
    ReverseView,
)

urlpatterns = [
    path("me/pro-interest", InterestView.as_view()),
    path("me/places/<slug:listing>/boost", BoostView.as_view()),
    path("me/places/<slug:listing>/boost/pay", PayBoostView.as_view()),
    path("me/places/<slug:listing>/checkout", CheckoutView.as_view()),
    path("staff/money", BookView.as_view(), name="staff-money"),
    path("staff/money/export", ExportView.as_view(), name="staff-money-export"),
    path("staff/money/<str:reference>/reverse", ReverseView.as_view(), name="staff-money-reverse"),
]
