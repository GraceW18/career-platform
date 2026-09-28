from django.shortcuts import render, redirect
from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import Group, Permission
from django.contrib.contenttypes.models import ContentType

from .forms import SignUpForm, JobSeekerProfileForm
from .models import JobSeekerProfile, RecruiterProfile

def _get_or_create_group(name, permission_specs):
    """
    Get Django auth Group by name, creating it if it doesn't exist.
    If newly created, assigns the given permissions to it.
    permission_specs is a list of (app_label, codename) tupes, e.g.:
        [('jobs', 'view_jobposting'), ('accounts', 'view_jobseekerprofile')]
    """
    group, created = Group.objects.get_or_create(name=name)
    if created:
        for app_label, codename in permission_specs:
            try:
                perm = Permission.objects.get(
                    codename=codename,
                    content_type__app_label=app_label,
                )
                group.permissions.add(perm)
            except Permission.DoesNotExist:
                pass
    return group

# Permissions granted to each role group on creation
JOB_SEEKER_PERMISSIONS = [
    ('jobs',         'view_jobposting'),            # browse job listings
    ('accounts',     'view_jobseekerprofile'),      # view own profile
    ('accounts',     'change_jobseekerprofile'),    # edit own profile
    ('applications', 'add_application'),            # apply to job
    ('applications', 'view_application'),           # view own applications
]

RECRUITER_PERMISSIONS = [
    ('jobs',         'view_jobposting'),            # view job listings
    ('jobs',         'add_jobposting'),
    ('jobs',         'change_jobposting'),
    ('jobs',         'delete_jobposting'),
    ('accounts',     'add_recruiterprofile'),
    ('accounts',     'delete_recruiterprofile'),
    ('accounts',     'view_recruiterprofile'),      # view own profile
    ('accounts',     'view_jobseekerprofile'),
    ('accounts',     'change_recruiterprofile'),    # edit own profile
    ('applications', 'view_application'),           # view candidate applications
]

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
                group = _get_or_create_group('Recruiter', RECRUITER_PERMISSIONS)
            else:
                JobSeekerProfile.objects.create(user=user)
                group = _get_or_create_group('Job Seeker', JOB_SEEKER_PERMISSIONS)
            user.groups.add(group)
            login(request, user)
            return redirect('home')
    else:
        form = SignUpForm()
    return render(request, 'signup.html', {'form': form})

@login_required
def profile(request):
    """
    View of loggin-in user's own profile
    """
    user = request.user

    if hasattr(user, 'recruiter_profile'):
        return render(request, 'profile_recruiter.html', {
            'profile': user.recruiter_profile,
        })
    if hasattr(user, 'job_seeker_profile'):
        return render(request, 'profile_jobseeker.html', {
            'profile': user.job_seeker_profile,
        })
    return render(request, 'profile_none.html')


@login_required
def profile_edit(request):
    """
    Self-service create/edit of the logged-in job seeker's own profile.
    Job seekers only; recruiters/others are sent back to their profile page.
    """
    user = request.user
    if not hasattr(user, 'job_seeker_profile'):
        messages.error(request, "Only job seekers can edit a job seeker profile.")
        return redirect('accounts:profile')

    profile = user.job_seeker_profile
    if request.method == 'POST':
        form = JobSeekerProfileForm(request.POST, request.FILES, instance=profile)
        if form.is_valid():
            form.save()
            messages.success(request, "Your profile has been updated.")
            return redirect('accounts:profile')
    else:
        form = JobSeekerProfileForm(instance=profile)

    return render(request, 'profile_jobseeker_edit.html', {'form': form})