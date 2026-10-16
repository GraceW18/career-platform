from django.urls import path
from . import views
from .maps import applicant_map

app_name = "candidates"
urlpatterns = [
    path("applicant-map/", applicant_map, name="applicant_map"),
    path("save-search/", views.save_candidate_search, name="save_search"),
    path("saved-searches/", views.saved_searches, name="saved_searches"),
    path(
        "saved-searches/<int:pk>/delete/",
        views.delete_saved_search,
        name="delete_search",
    ),
    path("saved-searches/<int:pk>/read/", views.mark_search_read, name="mark_read"),
]
