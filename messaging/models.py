from django.conf import settings
from django.db import models


class MessageQuerySet(models.QuerySet):
    def unread_for(self, user):
        return self.filter(
            models.Q(conversation__recruiter__user=user)
            | models.Q(conversation__candidate__user=user),
            is_read=False,
        ).exclude(sender=user)


class Conversation(models.Model):
    recruiter = models.ForeignKey("accounts.RecruiterProfile", on_delete=models.CASCADE)
    candidate = models.ForeignKey("accounts.JobSeekerProfile", on_delete=models.CASCADE)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["recruiter", "candidate"], name="unique_recruiter_candidate_conversation")
        ]


class Message(models.Model):
    conversation = models.ForeignKey(Conversation, on_delete=models.CASCADE, related_name="messages")
    sender = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    body = models.TextField(max_length=5000)
    sent_at = models.DateTimeField(auto_now_add=True)
    is_read = models.BooleanField(default=False, db_index=True)

    objects = MessageQuerySet.as_manager()

    class Meta:
        ordering = ["sent_at", "pk"]
