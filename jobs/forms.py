from django import forms
from .models import JobPosting

NOTE_MAX_LENGTH = 1000

SHARED_FIELDS = [
    "title",
    "company_name",
    "location",
    "description",
    "qualifications",
    "required_skills",
    "employment_type",
    "employment_period",
    "is_remote",
    "visa_sponsorship",
    "salary_min",
    "salary_max",
    "latitude",
    "longitude",
    "application_deadline",
]

SHARED_WIDGETS = {
    "application_deadline": forms.DateInput(attrs={"type": "date"}),
    "description": forms.Textarea(attrs={"rows": 5}),
    "qualifications": forms.Textarea(attrs={"rows": 4}),
    "latitude": forms.HiddenInput(),
    "longitude": forms.HiddenInput(),
}

class JobPostingCreateForm(forms.ModelForm):
    required_skills = forms.CharField(
        required=False,
        help_text='Enter skills separated by commas, e.g. Python, Django, SQL',
        widget=forms.TextInput(attrs={"placeholder": "Python, Django, SQL"}),
    )

    class Meta:
        model = JobPosting
        fields = SHARED_FIELDS
        widgets = SHARED_WIDGETS

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if self.instance.pk and isinstance(self.instance.required_skills, list):
            self.initial['required_skills'] = ', '.join(skill for skill in self.instance.required_skills if isinstance(skill, str))

    def clean_required_skills(self):
        value = self.cleaned_data.get("required_skills", "")
        if not value:
            return []
        return [skill.strip() for skill in value.split(",") if skill.strip()]

    def clean(self):
        cleaned_data = super().clean()
        salary_min = cleaned_data.get("salary_min")
        salary_max = cleaned_data.get("salary_max")

        if salary_min is not None and salary_max is not None and salary_min > salary_max:
            raise forms.ValidationError(
                "Minimum salary cannot be greater than maximum salary."
            )
        
        lat = cleaned_data.get("latitude")
        long = cleaned_data.get("longitude")

        if (lat is None) != (long is None):
            raise forms.ValidationError(
                "Location pin is not completed. Please select a location on the map or clean the pin."
            )
         
        if lat is not None and (-90 <= lat <= 90 and -180 <= long <= 180) is False:
            raise forms.ValidationError(
                "Location is pinned out of range."
            )

        return cleaned_data

class JobPostingEditForm(JobPostingCreateForm):
    class Meta(JobPostingCreateForm.Meta):
        fields = SHARED_FIELDS + ["status"]
