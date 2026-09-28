from django.db import models
from django.urls import reverse

class JobPosting(models.Model):
    class Status(models.TextChoices):
        # DRAFT: recruiter is still filling out the posting, not visible to job seekers yet.
        # OPEN: published and visible in search/listings (job seekers can apply)
        # CLOSED: no longer accepting new applications, but existing Application records for
        #         this posting are NOT deleted
        DRAFT = "draft", "Draft"
        OPEN = "open", "Open"
        CLOSED = "closed", "Closed"

    class EmploymentType(models.TextChoices):
        FULL_TIME = "full_time", "Full-time"
        PART_TIME = "part_time", "Part-time"
        INTERNSHIP = "internship", "Internship"
        CONTRACT = "contract", "Contract"

    recruiter = models.ForeignKey(
        "accounts.RecruiterProfile",
        on_delete=models.CASCADE,
        related_name="job_postings",
        null=True,
        blank=True,
    )

    title = models.CharField(max_length=255)
    company_name = models.CharField(max_length=255, blank=True)
    location = models.CharField(max_length=255, blank=True, help_text="City, state or region, e.g. Atlanta, GA")
    description = models.TextField(blank=True)
    qualifications = models.TextField(
        blank=True,
        help_text="Required qualifications for this role.",
    )

    required_skills = models.JSONField(default=list, blank=True)

    employment_type = models.CharField(
        max_length=20,
        choices=EmploymentType.choices,
        default=EmploymentType.FULL_TIME,
    )
    is_remote = models.BooleanField(default=False)
    visa_sponsorship = models.BooleanField(default=False)

    salary_min = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    salary_max = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)

    # Used by map features so the office can be shown on a job detail page.
    latitude = models.FloatField(
        null=True,
        blank=True,
        help_text="Latitude of the job location",
    )
    longitude = models.FloatField(
        null=True,
        blank=True,
        help_text="Longitude of the job location",
    )

    application_deadline = models.DateField(null=True, blank=True)

    employment_period = models.CharField(max_length=100, blank=True)

    status = models.CharField(
        max_length=10,
        choices=Status.choices,
        default=Status.DRAFT,
    )

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return self.title

    def get_absolute_url(self):
        return reverse("jobs:detail", kwargs={"pk": self.pk})

    @property
    def is_open(self):
        return self.status == self.Status.OPEN
