from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.auth.mixins import LoginRequiredMixin
from django.shortcuts import get_object_or_404, render
from django.shortcuts import redirect
from django.urls import reverse_lazy
from django.views.generic import CreateView, DetailView, ListView, UpdateView
from applications.models import Application
from django.db.models import Count, Q

from .forms import JobPostingCreateForm, JobPostingEditForm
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
    form_class = JobPostingCreateForm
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
    form_class = JobPostingEditForm
    template_name = "jobs/jobposting_form.html"

    def get_queryset(self):
        # ownership check of recruiter
        return JobPosting.objects.filter(recruiter=getattr(self.request.user, "recruiter_profile"))

    def form_valid(self, form):
        response = super().form_valid(form)
        messages.success(self.request, f'"{form.instance.title}" has been updated.')
        return response

    def get_success_url(self):
        return reverse_lazy("jobs:detail", kwargs={"pk": getattr(self, "object").pk}) # delays looking up a URL until code is run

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

    def get_context_data(self, **kwargs):
        """
        Story 3: passes flags to the template so the Apply button area can
        apply the correct state for each visitor type.
        """
        context = super().get_context_data(**kwargs)
        user = self.request.user
        posting = context["object"]

        if user.is_authenticated and hasattr(user, "job_seeker_profile"):
            job_seeker = getattr(user, "job_seeker_profile")
            context["is_job_seeker"] = True
            context["profile_complete"] = job_seeker.is_profile_complete
            context["missing_fields"] = job_seeker.missing_profile_fields

            # tells template whether or not job seeker has already applied (changes name of apply button)
            context["has_applied"] = posting.applications.filter(
                job_seeker=job_seeker
            ).exists()
        else:
            context["is_job_seeker"] = False
            context["profile_complete"] = False
            context["has_applied"] = False
        return context
            
class RecruiterJobPostingListView(RecruiterRequiredMixin, ListView):
    """
    "My Postings": a recruiter's personal dashboard of the created postings
    """

    model = JobPosting
    template_name = "jobs/my_postings.html"
    context_object_name = "postings"

    def get_queryset(self):
        recruiter = getattr(self.request.user, "recruiter_profile")
        return JobPosting.objects.filter(recruiter=recruiter).annotate(
            applicant_count=Count("applications"),
            new_count=Count("applications", filter=Q(applications__status="applied")),
        )

PIPELINE_GROUPS = {
    "incomplete": {
        "label": "Incomplete","description": "Applications that still need review.", "statuses": {Application.Status.APPLIED,},
    "new_status": Application.Status.APPLIED,},

    "in_progress": {
        "label": "In progress",
        "description": "Applications currently being evaluated.",
        "statuses": {
            Application.Status.REVIEW,
            Application.Status.INTERVIEW,
        },
        "new_status": Application.Status.REVIEW,
    },
    "complete": {
        "label": "Complete",
        "description": "Applications with a finished outcome.",
        "statuses": {
            Application.Status.OFFER,
            Application.Status.CLOSED,
        },
        "new_status": Application.Status.CLOSED,
    },
}

PIPELINE_STATUS_VALUES = {
    "incomplete": Application.Status.APPLIED,
    "in_progress": Application.Status.REVIEW,
    "complete": Application.Status.CLOSED,
}

@login_required
def posting_applications(request, pk):
    recruiter = getattr(request.user, "recruiter_profile", None)
    if recruiter is None:
        return redirect("home")

    posting = get_object_or_404(JobPosting, pk=pk, recruiter=recruiter)

    if request.method == "POST":
        try:
            application_id = int(request.POST.get("application_id", ""))

        except (TypeError, ValueError):
            messages.error(request, "Application not found.")
            return redirect("jobs:posting_applications", pk=posting.pk)

        application = get_object_or_404(
            Application, pk=application_id, job_posting=posting
        )

        # Kanban board things

        category = request.POST.get("category")

        if category:
            pipeline_group = PIPELINE_GROUPS.get(category)

            if pipeline_group is None:
                messages.error(request, "Choose a valid category.")

            else:
                application.status = pipeline_group["new_status"]
                application.save(update_fields=["status"])
        else:
            # the old code from earlier to make sure i dont break anything
            status = request.POST.get("status")
            valid_statuses = dict(Application.Status.choices)

            if status in valid_statuses:
                application.status = status
                application.save(update_fields=["status"])
                messages.success(request, "Application status updated.")
            else:
                messages.error(request, "Choose a valid application status.")

        return redirect("jobs:posting_applications", pk=posting.pk)

    applications = list(
        posting.applications
        .select_related("job_seeker__user")
        .order_by("-created_at")
    )
    pipeline_columns = []

    for key, group in PIPELINE_GROUPS.items():
        pipeline_columns.append({
            "key": key,
            "label": group["label"],
            "description": group["description"],
            "applications": [
                app for app in applications
                if app.status in group["statuses"]
            ],
        })

    return render(request, "jobs/posting_applications.html", {
        "posting": posting,
        "applications": applications,
        "pipeline_columns": pipeline_columns,
        "status_choices": Application.Status.choices,
    })
