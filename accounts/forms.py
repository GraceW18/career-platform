from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.models import User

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