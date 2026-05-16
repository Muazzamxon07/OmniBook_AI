from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static
from apps.books import views as book_views

urlpatterns = [
    path("admin/", admin.site.urls),
    path("", book_views.home, name="home"),
    path("books/", include("apps.books.urls")),
    path("reviews/", include("apps.reviews.urls")),
    path("accounts/", include("apps.accounts.urls")),
    path("curator/", include("apps.ai_curator.urls")),
    path("cart/", include("apps.orders.urls_cart")),
    path("orders/", include("apps.orders.urls_orders")),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
