import csv

from django.contrib import messages
from django.contrib.auth.decorators import login_required, user_passes_test
from django.contrib.auth.models import Group, User
from django.http import HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from applications.models import Application
from jobs.models import JobPosting
from reports.models import Report


ROLE_GROUPS = ["Job Seeker", "Recruiter"]


def _is_admin(user):
    return user.is_authenticated and user.is_staff


admin_required = user_passes_test(_is_admin)


def _role_label(user):
    if user.is_staff:
        return "Admin"
    group = user.groups.first()
    return group.name if group else "None"


@login_required
@admin_required
def dashboard(request):
    context = {
        "user_count": User.objects.count(),
        "job_count": JobPosting.objects.count(),
        "application_count": Application.objects.count(),
        "open_job_count": JobPosting.objects.filter(status=JobPosting.Status.OPEN).count(),
        "open_report_count": Report.objects.filter(
            status__in=[Report.Status.PENDING, Report.Status.REVIEWING]
        ).count(),
    }
    return render(request, "administration/dashboard.html", context)


#Story 21

@login_required
@admin_required
def users_list(request):
    users = User.objects.order_by("username").prefetch_related("groups")
    rows = [{"user": u, "role": _role_label(u)} for u in users]
    return render(
        request,
        "administration/users.html",
        {"rows": rows, "roles": ROLE_GROUPS + ["Admin"]},
    )


@login_required
@admin_required
@require_POST
def user_set_role(request, user_id):
    target = get_object_or_404(User, pk=user_id)
    new_role = request.POST.get("role", "")

    if new_role not in ROLE_GROUPS + ["Admin"]:
        messages.error(request, "Unknown role selected.")
        return redirect("admin_users")

    target.groups.clear()
    if new_role == "Admin":
        target.is_staff = True
    else:
        target.is_staff = False
        group, _ = Group.objects.get_or_create(name=new_role)
        target.groups.add(group)
    target.save()

    messages.success(request, f'{target.username} is now "{new_role}".')
    return redirect("admin_users")


@login_required
@admin_required
@require_POST
def user_toggle_active(request, user_id):
    target = get_object_or_404(User, pk=user_id)
    if target == request.user:
        messages.error(request, "You cannot deactivate your own account.")
        return redirect("admin_users")
    target.is_active = not target.is_active
    target.save()
    state = "reactivated" if target.is_active else "deactivated"
    messages.success(request, f"{target.username} has been {state}.")
    return redirect("admin_users")


#Story 22
@login_required
@admin_required
def jobs_list(request):
    postings = JobPosting.objects.select_related("recruiter__user").order_by("-created_at")
    return render(request, "administration/jobs.html", {"postings": postings})


@login_required
@admin_required
@require_POST
def job_close(request, job_id):
    posting = get_object_or_404(JobPosting, pk=job_id)
    posting.status = JobPosting.Status.CLOSED
    posting.save()
    messages.success(request, f'"{posting.title}" has been hidden (closed).')
    return redirect("admin_jobs")


@login_required
@admin_required
@require_POST
def job_delete(request, job_id):
    posting = get_object_or_404(JobPosting, pk=job_id)
    title = posting.title
    posting.delete()
    messages.success(request, f'"{title}" has been removed.')
    return redirect("admin_jobs")


#Story 23
def _csv_response(filename):
    response = HttpResponse(content_type="text/csv")
    response["Content-Disposition"] = f'attachment; filename="{filename}"'
    return response


@login_required
@admin_required
def export_users(request):
    response = _csv_response("users.csv")
    writer = csv.writer(response)
    writer.writerow(["id", "username", "email", "role", "is_active", "date_joined"])
    for user in User.objects.order_by("id").prefetch_related("groups"):
        writer.writerow([
            user.id,
            user.username,
            user.email,
            _role_label(user),
            user.is_active,
            user.date_joined.isoformat(),
        ])
    return response


@login_required
@admin_required
def export_jobs(request):
    response = _csv_response("job_postings.csv")
    writer = csv.writer(response)
    writer.writerow([
        "id", "title", "company_name", "recruiter", "status",
        "employment_type", "is_remote", "created_at",
    ])
    for job in JobPosting.objects.select_related("recruiter__user").order_by("id"):
        recruiter = job.recruiter.user.username if job.recruiter else ""
        writer.writerow([
            job.id,
            job.title,
            job.company_name,
            recruiter,
            job.status,
            job.employment_type,
            job.is_remote,
            job.created_at.isoformat(),
        ])
    return response


@login_required
@admin_required
def export_applications(request):
    response = _csv_response("applications.csv")
    writer = csv.writer(response)
    writer.writerow(["id", "job_seeker", "job_posting", "status", "created_at"])
    for app in Application.objects.select_related("job_seeker__user", "job_posting").order_by("id"):
        writer.writerow([
            app.id,
            app.job_seeker.user.username,
            app.job_posting.title,
            app.status,
            app.created_at.isoformat(),
        ])
    return response


@login_required
@admin_required
def reports_list(request):
    status = request.GET.get("status", "open")
    reports = Report.objects.select_related(
        "reporter", "reported_user", "reported_job", "reviewed_by"
    )
    if status == "open":
        reports = reports.filter(
            status__in=[Report.Status.PENDING, Report.Status.REVIEWING]
        )
    elif status in Report.Status.values:
        reports = reports.filter(status=status)

    return render(request, "administration/reports.html", {
        "reports": reports,
        "active_status": status,
        "status_choices": Report.Status.choices,
    })


@login_required
@admin_required
def report_detail(request, report_id):
    report = get_object_or_404(
        Report.objects.select_related(
            "reporter", "reported_user", "reported_job__recruiter__user", "reviewed_by"
        ),
        pk=report_id,
    )
    return render(request, "administration/report_detail.html", {
        "report": report,
        "status_choices": Report.Status.choices,
    })


@login_required
@admin_required
@require_POST
def report_update(request, report_id):
    report = get_object_or_404(Report, pk=report_id)
    new_status = request.POST.get("status", "")

    if new_status not in Report.Status.values:
        messages.error(request, "Unknown report status.")
        return redirect("admin_report_detail", report_id=report.pk)

    report.status = new_status
    report.admin_notes = request.POST.get("admin_notes", "").strip()
    report.reviewed_by = request.user
    report.save()

    messages.success(request, f"Report #{report.pk} marked \"{report.get_status_display()}\".")
    return redirect("admin_report_detail", report_id=report.pk)
