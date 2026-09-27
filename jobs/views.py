from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, render, redirect
from django.urls import reverse_lazy
from django.views.generic import CreateView, DetailView,ListView, UpdateView
from applications.models import Application
from accounts.models import JobSeekerProfile

from .forms import JobPostingForm
from .models import JobPosting

class RecruiterRequiredMixin(LoginRequiredMixin):
    """
    Reusable access-control: only logged-in users who have a RecruiterProfile can reach this view
    LoginRequiredMixin (Django's own class) handles the login and authentication check
    """
    def dispatch(self, request, *args, **kwargs):
        # runs before get()/post() to block unauthenticated request
        if request.user.is_authenticated and not hasattr(request.user, "recruiter_profile"):
            messages.error(request, "Only recruiters can manage job postings.")
            return redirect("/")
        return super().dispatch(request, *args, **kwargs)

class JobPostingCreateView(RecruiterRequiredMixin, CreateView):
    # Story 11: "Create and publish a job role"

    model = JobPosting
    form_class = JobPostingForm
    template_name = "jobs/jobposting_form.html"

    def form_valid(self, form):
        # only runs when Django confirms submitted data is valid

        # sets the owner server-side
        form.instance.recruiter = getattr(self.request.user, "recruiter_profile")

        # submitting this form always publishes (no separate "Save Draft" button yet), status becomes OPEN
        form.instance.status = JobPosting.Status.OPEN
        response = super().form_valid(form)

        # Confirmation message
        messages.success(
            self.request,
            f'"{form.instance.title}" has been published and is now visible to job seekers!',
        )
        return response

    def get_success_url(self):
        # Where recruiter is directed after posting job
        return reverse_lazy("jobs:detail", kwargs={"pk": getattr(self, "object").pk})

class JobPostingUpdateView(RecruiterRequiredMixin, UpdateView):
    # Story 11: "Edit an existing job role", looks up existing object + pre-fills form w/ current values

    model = JobPosting
    form_class = JobPostingForm
    template_name = "jobs/jobposting_form.html"

    def get_queryset(self):
        # ownership check of recruiter
        return JobPosting.objects.filter(recruiter=getattr(self.request.user, "recruiter_profile"))

    def form_valid(self, form):
        response = super().form_valid(form)
        messages.success(self.request, f'"{form.instance.title}" has been updated.')
        return response

    def get_success_url(self):
        return reverse_lazy("jobs:detail", kwargs={"pk": getattr(self, "object").pk}) # deays looking up a URL until code is run

class JobPostingDetailView(DetailView):
    """
    public-facing "view one job posting" page
    """

    model = JobPosting
    def get_queryset(self):
        qs = JobPosting.objects.all()
        user = self.request.user

        if user.is_authenticated and hasattr(user, "recruiter_profile"):
            # a recruiter viewing this page should see their OWN posting even if still Draft or already Closed, PLUS any other recrutier's Open postings like any other visitor
            recruiter = getattr(user, "recruiter_profile")
            return qs.filter(status=JobPosting.Status.OPEN) | qs.filter(recruiter=recruiter)

        # need to ask team: should search results still show Closed postings as "no longer accepting applications" instead of 404
        return qs.filter(status=JobPosting.Status.OPEN)


@login_required
def apply_to_job(request, pk):
    if request.method != "POST":
        return redirect("jobs:detail", pk=pk)

    job = get_object_or_404(JobPosting, pk=pk, status=JobPosting.Status.OPEN)
    if hasattr(request.user, "recruiter_profile"):
        messages.error(request, "Only job seekers can apply to postings.")
        return redirect("jobs:detail", pk=job.pk)

    profile, _ = JobSeekerProfile.objects.get_or_create(user=request.user)
    application, created = Application.objects.get_or_create(
        job_seeker=profile,
        job_posting=job,
    )
    if created:
        messages.success(request, "Your application has been submitted.")
    else:
        messages.info(request, "You have already applied to this job.")
    return redirect("jobs:detail", pk=job.pk)

class RecruiterJobPostingListView(RecruiterRequiredMixin, ListView):
    """
    "My Postings": a recruiter's personal dashboard of the created postings
    """

    model = JobPosting
    template_name = "jobs/my_postings.html"
    context_object_name = "postings"

    def get_queryset(self):
        recruiter = getattr(self.request.user, "recruiter_profile")
        return JobPosting.objects.filter(recruiter=recruiter)
        
    
