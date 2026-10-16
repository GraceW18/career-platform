from django import forms

from .models import Report


class ReportForm(forms.ModelForm):
    class Meta:
        model = Report
        fields = ["reason", "details"]
        widgets = {
            "details": forms.Textarea(attrs={
                "rows": 4,
                "placeholder": "Describe what is inappropriate, misleading, or abusive.",
            }),
        }
        labels = {
            "reason": "Why are you reporting this?",
            "details": "Additional details",
        }
