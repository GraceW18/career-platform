from django.conf import settings
from django.db import models


class Report(models.Model):
    class Reason(models.TextChoices):
        SPAM = "spam", "Spam or scam"
        INAPPROPRIATE = "inappropriate", "Inappropriate or offensive content"
        MISLEADING = "misleading", "Misleading or fraudulent"
        HARASSMENT = "harassment", "Harassment or abuse"
        OTHER = "other", "Other"

    class Status(models.TextChoices):
        PENDING = "pending", "Pending review"
        REVIEWING = "reviewing", "Under review"
        RESOLVED = "resolved", "Resolved (action taken)"
        DISMISSED = "dismissed", "Dismissed (no action)"

    reporter = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="reports_filed",
    )

    reported_user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="reports_against",
    )
    reported_job = models.ForeignKey(
        "jobs.JobPosting",
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="reports",
    )

    reason = models.CharField(max_length=20, choices=Reason.choices)
    details = models.TextField(blank=True)

    status = models.CharField(
        max_length=10,
        choices=Status.choices,
        default=Status.PENDING,
    )
    admin_notes = models.TextField(blank=True)
    reviewed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="reports_reviewed",
    )

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"Report #{self.pk} ({self.get_reason_display()})"

    @property
    def target_type(self):
        if self.reported_user_id:
            return "user"
        if self.reported_job_id:
            return "job"
        return "unknown"

    @property
    def target_label(self):
        if self.reported_user_id:
            return self.reported_user.username
        if self.reported_job_id:
            return self.reported_job.title
        return "—"

    @property
    def is_open(self):
        return self.status in (self.Status.PENDING, self.Status.REVIEWING)
