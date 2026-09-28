from django.db import models
from django.urls import reverse # using this in case we decide to change url name later!

class JobPosting(models.Model):
    """
    A job role created by a Recruiter (Story 11)
    """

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

    # Links this posting to recruiter who made it
    recruiter = models.ForeignKey(
        "accounts.RecruiterProfile",
        on_delete=models.CASCADE,
        related_name="job_postings",
        null=True,
        blank=True,
    )

    title = models.CharField(max_length=255)
    company_name = models.CharField(max_length=255, blank=True)
    description = models.TextField(blank=True)
    qualifications = models.TextField(
        blank=True,
        help_text="Required qualifications for this role.",
    )
    # Preferred skills are stored as JSON list of strings, e.g. ["Python", "Django", "SQL"].
    required_skills = models.JSONField(default=list, blank=True)

    employment_type = models.CharField(
        max_length=20,
        choices=EmploymentType.choices,
        default=EmploymentType.FULL_TIME,
    )
    is_remote = models.BooleanField(default=False)
    visa_sponsorship = models.BooleanField(default=False)

    # Decimal for money (so we avoid floating-point rounding errors in salary comparisons/filters)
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

    created_at = models.DateTimeField(auto_now_add=True) # sets once, on creation
    updated_at = models.DateTimeField(auto_now=True) # refreshed on every save

    class Meta:
        # Newest postings first
        ordering = ["-created_at"]

    def __str__(self):
        return self.title

    def get_absolute_url(self):
        # Lets Django templates/redirects do {{ object.get_absolute_url }}
        # instead of hardcoding URL pattern everywhere
        return reverse("jobs:detail", kwargs={"pk": self.pk})

    @property
    def is_open(self):
        # Convenience check for templates + views
        # "{% if object.is_open %}", where Story 3 (apply flow) checks status before letting jobseeker submit Application.
        return self.status == self.Status.OPEN