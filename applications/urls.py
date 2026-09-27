from django.urls import path
from . import views

app_name = "applications"

urlpatterns = [
    # review form + submission
    path("<int:job_id>/apply/", views.apply, name="apply"),
    # success page after submission
    path("<int:pk>/confirmation/", views.confirmation, name="confirmation"),
]