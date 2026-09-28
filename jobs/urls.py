from django.urls import path
from . import views

app_name = "jobs"
urlpatterns = [
    # /jobs/post/: form to create new posting
    path("post/", views.JobPostingCreateView.as_view(), name="post"),

    # /jobs/mine: logged-in recruiter's own postings list
    path("mine/", views.RecruiterJobPostingListView.as_view(), name="my_postings"),

    path("<int:pk>/applications/", views.posting_applications, name="posting_applications"),

    # public detail page for posting
    path("<int:pk>/", views.JobPostingDetailView.as_view(), name="detail"),

    # /jobs/<id>/edit/: edit form for one posting (owner-only, enforced in view)
    path("<int:pk>/edit/", views.JobPostingUpdateView.as_view(), name="edit")
]
