from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render

from jobs.models import JobPosting
from .forms import ApplicationForm
from .models import Application

@login_required
def apply(request, job_id):
    """
    Story 3: One-click application flow.
    GET -> Shows a review page pre-populated with job seeker's saved profile
           info, + text field for optional tailored note
    POST -> Validates the note, creates the Application record, redirects to
           the confirmation page.
    All access-control and validation runs on GET and POST so job seeker cannot 
    bypass them submitting directly to the URL
    """

    # 1: Only Job Seekers can apply
    if not hasattr(request.user, "job_seeker_profile"):
        messages.error(request, "Only job seekers can apply to job postings.")
        return redirect("jobs:detail", pk=job_id)
    job_seeker = request.user.job_seeker_profile
    posting = get_object_or_404(JobPosting, pk=job_id)

    #2: Posting MUST be open
    if not posting.is_open:
        messages.error(request, "This posting is no longer accepting applications.")
        return redirect("jobs:detail", pk=job_id)

    #3: Prevent duplicate applications
    already_applied = Application.objects.filter(
        job_seeker=job_seeker,
        job_posting=posting,
    ).exists()

    if already_applied:
        messages.info(request, "You have already applied to this posting.")
        return redirect("jobs:detail", pk=job_id)

    # Check that Profile is COMPLETE
    if not job_seeker.is_profile_complete:
        missing = ", ".join(job_seeker.missing_profile_fields)
        messages.warning(
            request,
            f"Please complete your profile before applying. Still needed: {missing}.",
        )
        return redirect("accounts:profile")

    # Form Handling
    if request.method == "POST":
        form = ApplicationForm(request.POST)
        if form.is_valid():
            application = form.save(commit=False)
            application.job_seeker = job_seeker
            application.job_posting = posting
            application.status = Application.Status.APPLIED
            application.save()

            messages.success(
                request,
                f'Your application to "{posting.title}" has been submitted!',
            )
            return redirect("applications:confirmation", pk=application.pk)
    else:
        # GET: render empty form alongside pre-filled profile review
        form = ApplicationForm()
    return render(request, "apply.html", {
        "posting": posting,
        "job_seeker": job_seeker,
        "form": form,
    })

@login_required
def confirmation(request, pk):
    """
    Story 3: A success page is shown after an application is submitted.
    Fetches specific application by pk and verifies it belongs to the current
    job seeker <- this prevents the possibility of one user viewing another user's confirmation
    """
    # Condition: the user MUST be a job seeker with a profile
    if not hasattr(request.user, "job_seeker_profile"):
        return redirect("home")
    application = get_object_or_404(
        Application,
        pk=pk,
        job_seeker=request.user.job_seeker_profile,
    )
    return render(request, "apply_confirmation.html", {"application": application})