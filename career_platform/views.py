from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST
from django.contrib.auth.decorators import login_required
from django.urls import reverse
from django.http import QueryDict
from accounts.models import JobSeekerProfile
from applications.models import Application
from jobs.models import JobPosting
from jobs.search import JobSearchForm, search_jobs
from jobs.recommendations import recommend_jobs, recommend_candidates
from django.db.models import Q
import math

def _is_recruiter(request):
    return request.user.is_authenticated and hasattr(request.user, 'recruiter_profile')

def home(request):
    return render(request, 'home.html')

def jobs_page(request):
    if _is_recruiter(request):
        return redirect('home')
    search_form, jobs = search_jobs(request.GET)
    cart_ids = request.session.get('job_cart', [])

    applied_ids = set()
    if request.user.is_authenticated and hasattr(request.user, 'job_seeker_profile'):
        applied_ids = set(
            request.user.job_seeker_profile.applications
            .values_list('job_posting_id', flat=True)
        )
    return render(request, 'jobs.html', {'jobs': jobs, 'search_form': search_form, 'search_query': request.GET.urlencode(), 'cart_ids': cart_ids, 'applied_ids': applied_ids})

def jobs_map_page(request):
    if _is_recruiter(request):
        return redirect('home')
    search_form, matches = search_jobs(request.GET)
    jobs = [job for job in matches if job.latitude is not None and job.longitude is not None
            and math.isfinite(job.latitude) and math.isfinite(job.longitude)
            and -90 <= job.latitude <= 90 and -180 <= job.longitude <= 180]
    map_jobs = [
        {'id': job.pk, 'title': job.title, 'company': job.company_name,
         'location': job.location, 'latitude': job.latitude, 'longitude': job.longitude,
         'url': job.get_absolute_url()}
        for job in jobs
    ]
    return render(request, 'jobs_map.html', {
        'map_jobs': map_jobs, 'jobs': jobs, 'search_form': search_form,
        'search_query': request.GET.urlencode(), 'unmapped_count': len(matches) - len(jobs),
    })

@require_POST
def add_to_cart(request, job_id):
    if _is_recruiter(request):
        return redirect('home')
    get_object_or_404(JobPosting, pk=job_id, status=JobPosting.Status.OPEN)
    cart_ids = request.session.get('job_cart', [])
    if job_id not in cart_ids:
        cart_ids.append(job_id)
        request.session['job_cart'] = cart_ids

    query = QueryDict(request.POST.get('search_query', ''))
    preserved = QueryDict(mutable=True)
    for key in JobSearchForm.base_fields:
        if key in query:
            preserved[key] = query[key]
    target = reverse('jobs_page')
    return redirect(target + ('?' + preserved.urlencode() if preserved else ''))

def cart_page(request):
    if _is_recruiter(request):
        return redirect('home')
    cart_ids = request.session.get('job_cart', [])
    jobs_by_id = {
        job.pk: job
        for job in JobPosting.objects.filter(pk__in=cart_ids)
    }
    jobs = [jobs_by_id[job_id] for job_id in cart_ids if job_id in jobs_by_id]
    return render(request, 'cart.html', {'jobs': jobs})

@require_POST
def remove_from_cart(request, job_id):
    if _is_recruiter(request):
        return redirect('home')
    cart_ids = request.session.get('job_cart', [])
    request.session['job_cart'] = [saved_id for saved_id in cart_ids if saved_id != job_id]
    return redirect('cart_page')

def candidates_page(request):
    if not _is_recruiter(request):
        return redirect('home')
    candidates = JobSeekerProfile.objects.filter(
        privacy_level=JobSeekerProfile.PrivacyLevel.PUBLIC
    ).select_related('user').order_by('user__first_name', 'user__last_name')

    skills = request.GET.get('skills', '').strip()
    location = request.GET.get('location', '').strip()
    projects = request.GET.get('projects', '').strip()

    if skills:
        candidates = candidates.filter(skills__icontains=skills)
    if location:
        candidates = candidates.filter(location__icontains=location)
    if projects:
        candidates = candidates.filter(projects__icontains=projects)
    
    return render(request, 'candidates.html', {
        'candidates': candidates,
        'skills_query': skills,
        'location_query': location,
        'projects_query': projects,
        'search_performed': bool(skills or location or projects),
    })

def applications_page(request):
    applications = Application.objects.none()
    if request.user.is_authenticated:
        applications = Application.objects.filter(
            job_seeker__user=request.user
        ).select_related('job_posting').order_by('-created_at')
    return render(request, 'applications.html', {'applications': applications})

@login_required
def notifications_page(request):
    """
    User Story 6: notifications page with a "Recommended Jobs" section
    User Story 17: "Recommended Candidates" section
    """
    user = request.user
    if hasattr(user, 'recruiter_profile'):
        return render(request, 'notifications.html', {
            'is_recruiter': True,
            'candidate_recommendations': recommend_candidates(user.recruiter_profile),
        })
    if hasattr(user, 'job_seeker_profile'):
        profile = request.user.job_seeker_profile
        return render(request, 'notifications.html', {
            'is_recruiter': False,
            'recommendations': recommend_jobs(profile),
            'has_skills': bool(profile.skill_list),
        })
    return redirect('home')

@login_required
def candidate_profile(request, pk):
    """
    Recruiter-facing view of a job seeker's public profile
    """
    if not _is_recruiter(request):
        return redirect('home')
    recruiter = request.user.recruiter_profile
    visible = JobSeekerProfile.objects.select_related('user').filter(
        Q(privacy_level=JobSeekerProfile.PrivacyLevel.PUBLIC)
        | Q(applications__job_posting__recruiter=recruiter),
        user__is_active=True,
    ).distinct()
    profile = get_object_or_404(visible, pk=pk)
    return render(request, 'profile_jobseeker.html', {
        'profile': profile,
        'viewing_candidate': True,
    })