from django.urls import path
from . import views

urlpatterns = [
    path("candidates/search/", views.search_candidates, name="candidate_search"),
]