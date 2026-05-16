from django.urls import path
from . import views

app_name = "books"

urlpatterns = [
    path("", views.book_list, name="list"),
    path("scan/", views.scan_cover, name="scan"),
    path("wishlist/", views.wishlist_view, name="wishlist"),
    path("<slug:slug>/", views.book_detail, name="detail"),
    path("<slug:slug>/wishlist/", views.wishlist_toggle, name="wishlist_toggle"),
]
