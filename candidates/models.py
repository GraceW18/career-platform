from django.db import models
from django.urls import reverse
from urllib.parse import urlencode


class SavedCandidateSearch(models.Model):
    recruiter = models.ForeignKey(
        "accounts.RecruiterProfile",
        on_delete=models.CASCADE,
        related_name="saved_candidate_searches",
    )
    name = models.CharField(max_length=80)
    skills = models.CharField(max_length=255, blank=True)
    location = models.CharField(max_length=255, blank=True)
    projects = models.CharField(max_length=255, blank=True)
    fingerprint = models.CharField(max_length=64)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["name", "pk"]
        constraints = [
            models.UniqueConstraint(
                fields=["recruiter", "fingerprint"],
                name="unique_recruiter_candidate_search",
            )
        ]

    def get_absolute_url(self):
        return reverse("candidates_page") + "?" + urlencode(self.criteria)

    @property
    def criteria(self):
        return {
            field: getattr(self, field) for field in ("skills", "location", "projects")
        }


class CandidateSearchMatch(models.Model):
    search = models.ForeignKey(
        SavedCandidateSearch, on_delete=models.CASCADE, related_name="matches"
    )
    candidate = models.ForeignKey(
        "accounts.JobSeekerProfile",
        on_delete=models.CASCADE,
        related_name="search_matches",
    )
    discovered_at = models.DateTimeField(auto_now_add=True)
    read_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-discovered_at", "-pk"]
        constraints = [
            models.UniqueConstraint(
                fields=["search", "candidate"], name="unique_saved_search_candidate"
            )
        ]
