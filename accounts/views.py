from django.shortcuts import render, redirect
from django.contrib.auth import login

from .forms import SignUpForm
from .models import JobSeekerProfile, RecruiterProfile

def signup(request):
    if request.method == 'POST':
        form = SignUpForm(request.POST)
        if form.is_valid():
            user = form.save()
            role = form.cleaned_data['role']

            if role == 'recruiter':
                RecruiterProfile.objects.create(
                    user = user,
                    company_name = form.cleaned_data['company_name'].strip(),
                )
            else:
                JobSeekerProfile.objects.create(user=user)
            login(request, user)
            return redirect('home')
    else:
        form = SignUpForm()
    return render(request, 'signup.html', {'form': form})


# Create your views here.
