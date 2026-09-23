from django.db import models


class JobPosting(models.Model):
    recruiter = models.ForeignKey(
        "accounts.RecruiterProfile",
        on_delete=models.CASCADE,
        related_name="job_postings",
        null=True,
        blank=True,
    )
    title = models.CharField(max_length=255)
    description = models.TextField(blank=True)
    latitude = models.FloatField(null=True, blank=True)
    longitude = models.FloatField(null=True, blank=True)

    def __str__(self):
        return self.title
