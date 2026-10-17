import hashlib
import json

from django import forms
from accounts.models import JobSeekerProfile


class CandidateSearchForm(forms.Form):
    skills = forms.CharField(required=False, max_length=255)
    location = forms.CharField(required=False, max_length=255)
    projects = forms.CharField(required=False, max_length=255)


class SaveCandidateSearchForm(CandidateSearchForm):
    name = forms.CharField(max_length=80, label="Search name")


def public_candidates():
    return (
        JobSeekerProfile.objects.filter(
            privacy_level=JobSeekerProfile.PrivacyLevel.PUBLIC,
            user__is_active=True,
        )
        .select_related("user")
        .order_by("user__first_name", "user__last_name", "pk")
    )


def matches_criteria(candidate, criteria):
    skills = criteria.get("skills", "").strip().casefold()
    return (
        (
            not skills
            or any(skills in str(skill).casefold() for skill in candidate.skill_list)
        )
        and criteria.get("location", "").strip().casefold()
        in candidate.location.casefold()
        and criteria.get("projects", "").strip().casefold()
        in candidate.projects.casefold()
    )


def search_candidates(parameters):
    form = CandidateSearchForm(parameters)
    if not form.is_valid():
        return form, []
    return form, [
        candidate
        for candidate in public_candidates()
        if matches_criteria(candidate, form.cleaned_data)
    ]


def criteria_fingerprint(criteria):
    normalized = {
        key: criteria[key].strip().casefold() for key in CandidateSearchForm.base_fields
    }
    return hashlib.sha256(json.dumps(normalized, sort_keys=True).encode()).hexdigest()
