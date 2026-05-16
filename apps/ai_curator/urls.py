from django.urls import path
from . import views

app_name = "ai_curator"

urlpatterns = [
    path("", views.curator, name="home"),
    path("search/", views.search, name="search"),
    path("collab/", views.collab_recommendations, name="collab"),
]
