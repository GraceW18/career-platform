import math

from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.models import User

from .models import JobSeekerProfile

class SignUpForm(UserCreationForm):
    ROLE_CHOICES = [
        ('job_seeker', 'Job Seeker: I am looking for work'),
        ('recruiter', 'Recruiter: I am hiring'),
    ]
    email = forms.EmailField(required=True)
    role = forms.ChoiceField(
        choices=ROLE_CHOICES,
        widget=forms.RadioSelect,
        label='I am signing up as a...',
    )
    # only required when role is recruiter
    company_name = forms.CharField(
        max_length=255,
        required=False,
        label='Company Name',
        help_text='Required for Recruiter Accounts',
    )

    class Meta:
        model = User
        fields = ['username', 'email']

    def clean(self):
        cleaned_data = super().clean()
        role = cleaned_data.get('role')
        company_name = cleaned_data.get('company_name', '').strip()
        if role == 'recruiter' and not company_name:
            self.add_error('company_name', 'Company name is required for recruiter accounts.')
        return cleaned_data


class JobSeekerProfileForm(forms.ModelForm):
    """
    Self-service create/edit form for a job seeker's own profile
    (headline, skills, education, work experience, links, resume, visibility).

    Email lives on the related User, not the profile, so it is exposed as an
    extra field here and written back to the User on save. Skills are stored as
    a JSON list on the model but edited here as a simple comma-separated string.
    """

    email = forms.EmailField(
        required=True,
        label='Email',
        help_text='Recruiters use this to contact you.',
    )
    # headline drives the "profile complete" check used by the apply flow, so
    # require it here to steer job seekers toward an applyable profile.
    headline = forms.CharField(
        max_length=255,
        required=True,
        widget=forms.TextInput(attrs={'placeholder': 'e.g. Senior Backend Engineer'}),
    )
    skills = forms.CharField(
        required=False,
        label='Skills',
        help_text='Separate skills with commas, e.g. Python, Django, SQL.',
        widget=forms.TextInput(attrs={'placeholder': 'Python, Django, SQL'}),
    )

    class Meta:
        model = JobSeekerProfile
        fields = ['headline', 'education', 'experience', 'links', 'privacy_level', 'resume', 'location', 'projects', 'latitude', 'longitude']
        widgets = {
            'education': forms.Textarea(attrs={'rows': 4}),
            'experience': forms.Textarea(attrs={'rows': 4}),
            'links': forms.Textarea(attrs={'rows': 3, 'placeholder': 'One link per line'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Prefill the extra fields from the existing instance.
        if self.instance and self.instance.pk:
            self.fields['email'].initial = self.instance.user.email
            self.fields['skills'].initial = ', '.join(str(skill) for skill in self.instance.skill_list)

    def clean(self):
        data = super().clean()
        latitude, longitude = data.get('latitude'), data.get('longitude')
        if (latitude is None) != (longitude is None):
            self.add_error(None, 'Provide both latitude and longitude, or clear both.')
        for field in ('latitude', 'longitude'):
            value = data.get(field)
            if value is not None:
                if not math.isfinite(value):
                    self.add_error(field, 'Enter a finite coordinate.')
                else:
                    data[field] = round(value, 2)
        return data

    def clean_skills(self):
        raw = self.cleaned_data.get('skills', '')
        return [s.strip() for s in raw.split(',') if s.strip()]

    def save(self, commit=True):
        profile = super().save(commit=False)
        # `skills` is not a Meta field, so set it explicitly from cleaned data.
        profile.skills = self.cleaned_data['skills']
        if commit:
            profile.save()
            profile.user.email = self.cleaned_data['email']
            profile.user.save(update_fields=['email'])
        return profile