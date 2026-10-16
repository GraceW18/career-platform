from functools import wraps
from urllib.parse import urlparse
import json
import logging
import smtplib
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.mail import EmailMessage
from django.core.validators import validate_email
from django.http import FileResponse, Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.clickjacking import xframe_options_sameorigin
from jobs.models import JobPosting
from .forms import ApplicationForm, CandidateEmailForm
from .models import Application

logger = logging.getLogger(__name__)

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

# Story 20: Recruiter reviews a candidate's profile + application in one place (helper methods)
def recruiter_required(view_func):
    @login_required
    @wraps(view_func)
    def wrapper(request, *args, **kwargs):
        if not hasattr(request.user, "recruiter_profile"):
            messages.error(request, "Only recruiters can review applicants.")
            return redirect("home")
        return view_func(request, *args, **kwargs)
    return wrapper

def _skill_match(candidate_skills, required_skills):
    """
    Compares the candidate's skills against the posting's required skills (case-insensitive)
    so recruiter can see fit at a glance.
    Returns (matched, missing) lists, in the posting's own order + spelling
    """
    have = {str(skill).strip().lower() for skill in candidate_skills if str(skill).strip()}
    matched, missing = [], []
    for skill in required_skills:
        skill_str = str(skill).strip()
        if not skill_str:
            continue
        (matched if skill.lower() in have else missing).append(skill_str)
    return matched, missing

def _profile_links(profile):
    """
    Portfolio/profile links as a list of {"text", "href"} dicts.
    """
    raw = getattr(profile, "links", None)
    if isinstance(raw, str):
        lines = raw.splitlines()
    elif isinstance(raw, (list, tuple)):
        lines = [str(item) for item in raw]
    else:
        return []
    results = []
    for line in lines:
        line = line.strip()
        if not line:
            continue
        parsed = urlparse(line)
        if parsed.scheme in ("http", "https"):
            text = parsed.netloc or line # e.g. "github.com"
            results.append({"text": text, "href": line})
        else:
            results.append({"text": line, "href": None})
    return results

# Story 20 Views
@recruiter_required
def applicant_list(request, job_id):
    """
    Applicant list for one posting

    Shows every candidate who applied to a specific job posting, ordered newest-first.
    Each row links to applicant_detail for the full one-page review.
    Only the recrutier who OWNS the posting can access this view
    -> ownership is enforced by filtering on `recruiter` in QuerySet lookup
    """
    recruiter = request.user.recruiter_profile
    posting = get_object_or_404(JobPosting, pk=job_id, recruiter=recruiter)
    applications = (
        Application.objects.filter(job_posting=posting)
        .select_related("job_seeker__user")
        .order_by("-created_at")
    )
    return render(request, "applications/applicant_list.html", {
        "posting": posting,
        "applications": applications,
    })

@recruiter_required
def applicant_detail(request, pk):
    """
    Story 20 Single-page candidate review
    Displays a candidate's full porfile and application details + job's requirements in one view
    """
    recruiter = request.user.recruiter_profile
    application = get_object_or_404(
        Application.objects.select_related(
            "job_seeker__user",
            "job_posting__recruiter",
        ),
        pk=pk,
        job_posting__recruiter=recruiter,
    )
    profile = application.job_seeker
    posting = application.job_posting

    # Clean both skill sets using clean_skills
    req_skills = clean_skills(posting.required_skills)
    user_skills = clean_skills(profile.skills)

    # Case-insensitive matching logic
    user_skills_lower = [s.lower() for s in user_skills]
    req_skills_lower = [r.lower() for r in req_skills]

    matched_skills = [s for s in user_skills if s.lower() in req_skills_lower]
    missing_skills = [r for r in req_skills if r.lower() not in user_skills_lower]

    links = _profile_links(profile)
    has_resume = bool(profile.resume)

    # Calculate percentage (prevents DivisionByZeroError)
    total_required = len(req_skills)
    matched_count = len(matched_skills)
    match_percentage = int((matched_count / total_required) * 100) if total_required > 0 else 0

    return render(request, "applications/applicant_detail.html", {
        "application": application,
        "profile": profile,
        "posting": posting,
        "user_skills": user_skills,
        "matched_skills": matched_skills,
        "missing_skills": missing_skills,
        "match_percentage": match_percentage,
        "links": links,
        "has_resume": has_resume,
    })

@recruiter_required
@xframe_options_sameorigin
def applicant_resume(request, pk):
    """
    Serve the candidate's resume PDF in-browser (inside an iframe on the applicant_detail page).
    """
    recruiter = request.user.recruiter_profile
    application = get_object_or_404(
        Application.objects.select_related(
            "job_seeker__user",
            "job_posting__recruiter",
        ),
        pk=pk,
        job_posting__recruiter=recruiter,
    )
    profile = application.job_seeker
    if not profile.resume:
        raise Http404("No resume on file for this candidate.")
    return FileResponse(profile.resume.open("rb"), content_type="application/pdf")


@recruiter_required
def email_candidate(request, pk):
    recruiter = request.user.recruiter_profile
    application = get_object_or_404(
        Application.objects.select_related(
            "job_seeker__user",
            "job_posting__recruiter",
        ),
        pk=pk,
        job_posting__recruiter=recruiter,
    )

    candidate_email = (application.job_seeker.user.email or "").strip()
    recruiter_email = (request.user.email or "").strip()
    logger.warning(
        "Email diagnostics: loaded email request application=%s candidate=%s recruiter=%s",
        application.pk,
        candidate_email,
        recruiter_email,
    )

    try:
        validate_email(candidate_email)
    except ValidationError:
        logger.warning(
            "Email diagnostics: candidate email validation failed application=%s",
            application.pk,
        )
        messages.error(request, "Candidate's email is invalid. Cannot send email.")
        return redirect("applications:applicant_detail", pk=application.pk)
    logger.warning("Email diagnostics: candidate email validation passed")

    try:
        validate_email(recruiter_email)
    except ValidationError:
        logger.warning(
            "Email diagnostics: recruiter email validation failed application=%s",
            application.pk,
        )
        messages.error(request, "Your email is invalid. Cannot send email.")
        return redirect("applications:applicant_detail", pk=application.pk)
    logger.warning("Email diagnostics: recruiter email validation passed")

    if request.method == "POST":
        logger.warning("Email diagnostics: POST request received application=%s", application.pk)
        form = CandidateEmailForm(request.POST)
        if form.is_valid():
            logger.warning(
                "Email diagnostics: form validation passed application=%s",
                application.pk,
            )
            try:
                logger.warning(
                    "Email diagnostics: connecting to SMTP host=%s port=%s tls=%s user=%s",
                    settings.EMAIL_HOST,
                    settings.EMAIL_PORT,
                    settings.EMAIL_USE_TLS,
                    settings.EMAIL_HOST_USER,
                )
                EmailMessage(
                    subject=form.cleaned_data["subject"],
                    body=form.cleaned_data["message"],
                    from_email=recruiter_email,
                    to=[candidate_email],
                    reply_to=[recruiter_email],
                ).send(fail_silently=False)
            except (smtplib.SMTPException, OSError):
                logger.exception(
                    "Email diagnostics: SMTP send failed application=%s host=%s port=%s",
                    application.pk,
                    settings.EMAIL_HOST,
                    settings.EMAIL_PORT,
                )
                messages.error(
                    request,
                    "The email could not be sent because the mail service "
                    "was temporarily unavailable. Please try again.",
                )
                return redirect(
                    "applications:applicant_detail",
                    pk=application.pk,
                )
            logger.warning("Email diagnostics: SMTP send completed successfully")
            messages.success(request, f"Email sent to {candidate_email}.")
            return redirect("applications:applicant_detail", pk=application.pk)
        messages.error(request, "The email could not be sent. Please correct the form errors and try again.")
        logger.warning(
            "Email diagnostics: form validation failed application=%s errors=%s",
            application.pk,
            form.errors.as_json(),
        )
    else:
        form = CandidateEmailForm()

    return render(
        request,
        "applications/email_candidate.html",
        {
            "form": form,
            "application": application,
            "candidate": application.job_seeker,
            "posting": application.job_posting,
        },
    )

# Ensure skills are converted from JSON/string format into clean Python lists
def clean_skills(skills_data):
    if isinstance(skills_data, str):
        try:
            skills_data = json.loads(skills_data)
        except json.JSONDecodeError:
            return []
    if isinstance(skills_data, list):
        # Unwrap any accidentally nested JSON strings inside list elements
        cleaned = []
        for item in skills_data:
            if isinstance(item, str) and item.startswith("["):
                try:
                    cleaned.extend(json.loads(item))
                except json.JSONDecodeError:
                    cleaned.append(item.strip('"\''))
            else:
                cleaned.append(str(item).strip('"\''))
        return cleaned
    return []
