from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from django.shortcuts import get_object_or_404, redirect, render

from jobs.models import JobPosting

from .forms import ReportForm


@login_required
def report_job(request, job_id):
    job = get_object_or_404(JobPosting, pk=job_id)
    if request.method == "POST":
        form = ReportForm(request.POST)
        if form.is_valid():
            report = form.save(commit=False)
            report.reporter = request.user
            report.reported_job = job
            report.save()
            messages.success(request, "Thanks — your report has been submitted for review.")
            return redirect("jobs:detail", pk=job.pk)
    else:
        form = ReportForm()
    return render(request, "reports/report_form.html", {
        "form": form,
        "target_label": job.title,
        "target_kind": "job posting",
    })


@login_required
def report_user(request, user_id):
    target = get_object_or_404(User, pk=user_id)
    if target == request.user:
        messages.error(request, "You cannot report your own account.")
        return redirect("home")
    if request.method == "POST":
        form = ReportForm(request.POST)
        if form.is_valid():
            report = form.save(commit=False)
            report.reporter = request.user
            report.reported_user = target
            report.save()
            messages.success(request, "Thanks — your report has been submitted for review.")
            return redirect("home")
    else:
        form = ReportForm()
    return render(request, "reports/report_form.html", {
        "form": form,
        "target_label": target.username,
        "target_kind": "user",
    })
