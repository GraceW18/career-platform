from django import forms
from .models import Application

# Character limit enforced at form layer.
NOTE_MAX_LENGTH = 1000
EMAIL_SUBJECT_MAX_LENGTH = 200
EMAIL_BODY_MAX_LENGTH = 5000

class ApplicationForm(forms.ModelForm):
    """
    Story 3: form shown during the one-click application review step.
    Only exposes tailored note. All other application data (job seeker,
    job posting, status, timestamp) is pre-populated server-side in the view, not by user.
    """

    tailored_note = forms.CharField(
        required=False,
        max_length=NOTE_MAX_LENGTH,
        label="Tailored note to recruiter",
        help_text=(
            f"Optional. Tell the recruiter why you're a great fit for this specific role. "
            f"Max {NOTE_MAX_LENGTH} characters."
        ),
        widget=forms.Textarea(attrs={
            "rows": 5,
            "placeholder": "e.g. I'm especially excited about this role because...",
        }),
    )

    class Meta:
        model = Application
        fields = ["tailored_note"]
class CandidateEmailForm(forms.Form):
    subject = forms.CharField(
        required=True,
        max_length=EMAIL_SUBJECT_MAX_LENGTH,
        widget=forms.TextInput(attrs={
            "placeholder": "Email subject",
        }),
    )

    message = forms.CharField(
        max_length=EMAIL_BODY_MAX_LENGTH,
        required=True,
        widget=forms.Textarea(attrs={
            "rows": 10,
            "placeholder": "Write your email to the candidate here.",
        }),
    )
