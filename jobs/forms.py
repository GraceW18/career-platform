from django import forms
from .models import JobPosting

class JobPostingForm(forms.ModelForm):
    """
    Handles inputs + validation for creating/editing a JobPosting

    This is used by both JobPostingCreateView and JobPostingUpdateView in views.py
    """
    class Meta:
        model = JobPosting
        fields = [
            "title",
            "company_name", 
            "description", 
            "qualifications",
            "required_skills",
            "employment_type",
            "is_remote",
            "visa_sponsorship",
            "salary_min",
            "salary_max",
            "latitude", 
            "longitude",
            "application_deadline",
        ]
        widgets = {
            # date picker in browser
            "application_deadline": forms.DateInput(attrs={"type": "date"}),
            "description": forms.Textarea(attrs={"rows": 5}),
            "qualifications": forms.Textarea(attrs={"rows": 4}),
        }

    def clean(self):
        # checks that data in input fields is valid
        cleaned_data = super().clean()
        salary_min = cleaned_data.get("salary_min")
        salary_max = cleaned_data.get("salary_max")

        if salary_min is not None and salary_max is not None and salary_min > salary_max:
            raise forms.ValidationError(
                "Minimum salary cannot be greater than maximum salary."
            )

        return cleaned_data