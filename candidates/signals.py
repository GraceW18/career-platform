from django.conf import settings
from django.db.models.signals import post_save
from django.dispatch import receiver

from accounts.models import JobSeekerProfile
from .services import refresh_candidate


@receiver(post_save, sender=JobSeekerProfile)
def candidate_changed(sender, instance, raw=False, **kwargs):
    if not raw:
        refresh_candidate(instance)


@receiver(post_save, sender=settings.AUTH_USER_MODEL)
def candidate_account_changed(sender, instance, raw=False, **kwargs):
    if not raw:
        profile = (
            JobSeekerProfile.objects.filter(user=instance)
            .select_related("user")
            .first()
        )
        if profile is not None:
            refresh_candidate(profile)
