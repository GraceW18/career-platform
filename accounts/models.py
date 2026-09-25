from django.conf import settings
from django.db import models


class JobSeekerProfile(models.Model):
    class PrivacyLevel(models.TextChoices):
        PUBLIC = "public", "Public"
        CONNECTIONS = "connections", "Connections only"
        PRIVATE = "private", "Private"

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="job_seeker_profile",
    )
    headline = models.CharField(max_length=255, blank=True)
    skills = models.JSONField(default=list, blank=True)
    education = models.TextField(blank=True)
    experience = models.TextField(blank=True)
    privacy_level = models.CharField(
        max_length=20,
        choices=PrivacyLevel.choices,
        default=PrivacyLevel.PUBLIC,
    )
    location = models.CharField(max_length=255, blank=True)
    projects = models.TextField(blank=True, help_text="List your projects and separate them by commas.")

    def __str__(self):
        return f"{self.user.username}'s Profile"


class RecruiterProfile(models.Model):
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="recruiter_profile",
    )
    company_name = models.CharField(max_length=255)
    department = models.CharField(max_length=255, blank=True)

    def __str__(self):
        return f"{self.company_name} recruiter profile"
