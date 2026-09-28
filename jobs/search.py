"""Shared validated search for the existing list and Leaflet map pages."""

from django import forms
from .models import JobPosting


class JobSearchForm(forms.Form):
    title = forms.CharField(required=False, max_length=255, label="Job title")
    skills = forms.CharField(
        required=False,
        max_length=1000,
        help_text="Comma-separated skills; every skill must match.",
    )
    location = forms.CharField(required=False, max_length=255)
    salary_min = forms.DecimalField(
        required=False,
        min_value=0,
        max_digits=10,
        decimal_places=2,
        label="Minimum annual salary (USD)",
    )
    salary_max = forms.DecimalField(
        required=False,
        min_value=0,
        max_digits=10,
        decimal_places=2,
        label="Maximum annual salary (USD)",
    )
    work_mode = forms.ChoiceField(
        required=False,
        choices=[("", "Any arrangement"), ("remote", "Remote"), ("on_site", "On-site")],
    )
    sponsorship = forms.ChoiceField(
        required=False,
        label="Visa sponsorship",
        choices=[
            ("", "Any sponsorship status"),
            ("yes", "Available"),
            ("no", "Not offered"),
        ],
    )

    def clean(self):
        data = super().clean()
        low, high = data.get("salary_min"), data.get("salary_max")
        if low is not None and high is not None and low > high:
            self.add_error("salary_max", "Maximum salary must be at least the minimum.")
        return data


def search_jobs(parameters):
    form = JobSearchForm(parameters)
    if not form.is_valid():
        return form, []
    values = form.cleaned_data
    jobs = JobPosting.objects.filter(status=JobPosting.Status.OPEN).order_by(
        "title", "pk"
    )
    for field in ("title", "location"):
        if values[field]:
            jobs = jobs.filter(**{field + "__icontains": values[field]})
    # Inclusive interval overlap. Unknown bounds cannot satisfy the relevant comparison.
    if values["salary_min"] is not None:
        jobs = jobs.filter(salary_max__gte=values["salary_min"])
    if values["salary_max"] is not None:
        jobs = jobs.filter(salary_min__lte=values["salary_max"])
    if values["work_mode"]:
        jobs = jobs.filter(is_remote=values["work_mode"] == "remote")
    if values["sponsorship"]:
        jobs = jobs.filter(visa_sponsorship=values["sponsorship"] == "yes")
    required = {
        skill.strip().casefold()
        for skill in values["skills"].split(",")
        if skill.strip()
    }
    # Preserve the team's JSON skill schema. SQLite has no JSON containment lookup;
    # exact matching here is portable to PythonAnywhere's MySQL as well.
    return form, [
        job
        for job in jobs
        if required.issubset(
            {
                skill.strip().casefold()
                for skill in job.required_skills
                if isinstance(skill, str)
            }
            if isinstance(job.required_skills, list)
            else set()
        )
    ]
