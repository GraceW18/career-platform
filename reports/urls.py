from django.urls import path

from . import views

app_name = "reports"
urlpatterns = [
    path("job/<int:job_id>/", views.report_job, name="report_job"),
    path("user/<int:user_id>/", views.report_user, name="report_user"),
]
