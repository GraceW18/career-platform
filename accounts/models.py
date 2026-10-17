from django.conf import settings
from django.core.validators import FileExtensionValidator, MinValueValidator, MaxValueValidator
from django.db import models


class JobSeekerProfile(models.Model):
    """Model for the job seeker's profile.
    class PrivacyLevel(models.TextChoices):
        PUBLIC = "public", "Public"
        CONNECTIONS = "connections", "Connections only"
        PRIVATE = "private", "Private"
        """
    
    class PrivacyLevel(models.TextChoices):
        PUBLIC = "public", "Public: any recuriter can find my profile"
        PRIVATE = "private", "Private: only recruiters I apply to can see it."

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="job_seeker_profile",
    )
    headline = models.CharField(max_length=255, blank=True)
    skills = models.JSONField(default=list, blank=True)
    education = models.TextField(blank=True)
    experience = models.TextField(blank=True)
    links = models.TextField(
        blank=True,
        help_text="Relevant links (portfolio, LinkedIn, GitHub, etc.), one per line.",
    )
    privacy_level = models.CharField(
        max_length=20,
        choices=PrivacyLevel.choices,
        default=PrivacyLevel.PUBLIC,
        help_text = "Controls whether recruiters can find you in the Candidates directory.",
    )
    
    location = models.CharField(max_length=255, blank=True)
    latitude = models.FloatField(null=True, blank=True, validators=[MinValueValidator(-90), MaxValueValidator(90)])
    longitude = models.FloatField(null=True, blank=True, validators=[MinValueValidator(-180), MaxValueValidator(180)])
    projects = models.TextField(blank=True, help_text="List your projects and separate them by commas.")

    resume = models.FileField(
        upload_to="resumes/",
        blank=True,
        null=True,
        validators=[FileExtensionValidator(allowed_extensions=['pdf'])],
        help_text='PDF resume, uploaded via the profile creation form.',
    )

    @property
    def skill_list(self):
        """Returns skills as a clean list regardless of storage format."""
        if isinstance(self.skills, dict):
            return list(self.skills.keys())
        if isinstance(self.skills, (list, tuple)):
            return [str(s).strip() for s in self.skills if str(s).strip()]
        return []

    @property
    def is_profile_complete(self):
        """
        Restriction I made: a job seeker must have the minimum profile info before applying.
        Currently requires a headline and an email address on their account.
        NOTE: we can expand this check as more required profile fields are added
        (e.g resume upload from Aniketh's user story, phone number, etc.)

        #TODO: add resume condition back when Aniketh done of user story
        """
        return bool(self.headline and self.user.email)

    @property
    def missing_profile_fields(self):
        """
        Returns a human-readable list of what's still needed to complete the profile.
        Used in the apply view to tell the job seeker exactly what to fill in.
        """
        missing = []
        if not self.headline:
            missing.append("a headline")
        if not self.user.email:
            missing.append("an email address")
        """
        if not self.resume:
            missing.append("a resume (PDF)")
        """
        return missing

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
