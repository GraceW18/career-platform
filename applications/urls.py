from django.urls import path
from . import views

app_name = "applications"

urlpatterns = [
    # review form + submission
    path("<int:job_id>/apply/", views.apply, name="apply"),
    # success page after submission
    path("<int:pk>/confirmation/", views.confirmation, name="confirmation"),

    # Story 20: recruiter reviews candidates
    # applicant list for one posting
    path("job/<int:job_id>/applicants/", views.applicant_list, name="applicant_list"),
    # candidate-review page: profile + application + role, in one place
    path("<int:pk>/review/", views.applicant_detail, name="applicant_detail"),
    #resume PDF
    path("<int:pk>/resume/", views.applicant_resume, name="applicant_resume"),

    #User story 16: recruiter sends email to candidate
    path("<int:pk>/email/", views.email_candidate, name="email_candidate"),


]