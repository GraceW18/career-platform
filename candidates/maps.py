import math

from django import forms
from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect, render

from accounts.models import JobSeekerProfile
from jobs.models import JobPosting


class ApplicantMapForm(forms.Form):
    job = forms.ModelChoiceField(
        queryset=JobPosting.objects.none(),
        required=False,
        empty_label="All my postings",
        label="Job posting",
    )

    def __init__(self, recruiter, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["job"].queryset = recruiter.job_postings.order_by("title", "pk")


def valid_location(profile):
    return (
        profile.latitude is not None
        and profile.longitude is not None
        and math.isfinite(profile.latitude)
        and math.isfinite(profile.longitude)
        and -90 <= profile.latitude <= 90
        and -180 <= profile.longitude <= 180
    )


@login_required
def applicant_map(request):
    if not hasattr(request.user, "recruiter_profile"):
        return redirect("home")
    recruiter = request.user.recruiter_profile
    form = ApplicantMapForm(recruiter, request.GET)
    candidates = []
    if form.is_valid():
        filters = {
            "applications__job_posting__recruiter": recruiter,
            "user__is_active": True,
        }
        if form.cleaned_data["job"]:
            filters["applications__job_posting"] = form.cleaned_data["job"]
        candidates = list(
            JobSeekerProfile.objects.filter(**filters)
            .select_related("user")
            .order_by("user__first_name", "user__last_name", "pk")
            .distinct()
        )
    mapped = [candidate for candidate in candidates if valid_location(candidate)]
    return render(
        request,
        "candidates/applicant_map.html",
        {
            "form": form,
            "candidates": candidates,
            "mapped_count": len(mapped),
            "unmapped_count": len(candidates) - len(mapped),
            "map_candidates": [
                {
                    "id": candidate.pk,
                    "latitude": round(candidate.latitude, 2),
                    "longitude": round(candidate.longitude, 2),
                }
                for candidate in mapped
            ],
        },
    )
